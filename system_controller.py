import time
import numpy as np
import pyautogui
from typing import Tuple, Optional
from config import (
    SCREEN_WIDTH, SCREEN_HEIGHT, MOUSE_SMOOTHING_ALPHA,
    FRAME_MARGIN_X, FRAME_MARGIN_Y, FRAME_WIDTH, FRAME_HEIGHT,
    VOLUME_MIN_DIST, VOLUME_MAX_DIST, VOLUME_CHANGE_STEP
)
from logger import logger

# Try initializing Pycaw for Windows Master Volume Control
try:
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    PYCAW_AVAILABLE = True
except Exception as e:
    PYCAW_AVAILABLE = False
    logger.warning(f"Pycaw initialization skipped (Non-Windows or missing driver): {e}")

# PyAutoGUI Safety configuration
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.0

class SystemController:
    """
    Handles physical OS interaction:
    1. Windows Audio Volume adjustment based on gesture pinch distance.
    2. Virtual Mouse positioning with Exponential Moving Average (EMA) smoothing and click triggers.
    """
    def __init__(self):
        # Mouse control variables
        self.prev_x, self.prev_y = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        self.curr_x, self.curr_y = self.prev_x, self.prev_y
        self.last_click_time = 0.0
        self.click_cooldown = 0.35  # seconds

        # Volume control variables
        self.volume_level = 50.0  # Percentage 0 - 100
        self.volume_endpoint = None

        if PYCAW_AVAILABLE:
            try:
                speakers = AudioUtilities.GetSpeakers()
                if hasattr(speakers, 'EndpointVolume'):
                    self.volume_endpoint = speakers.EndpointVolume
                else:
                    interface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                    self.volume_endpoint = interface.QueryInterface(IAudioEndpointVolume)
                
                # Read initial system volume
                current_vol_scalar = self.volume_endpoint.GetMasterVolumeLevelScalar()
                self.volume_level = current_vol_scalar * 100.0
                logger.info(f"Pycaw Master Volume Controller initialized. Current system volume: {self.volume_level:.1f}%")
            except Exception as err:
                logger.warning(f"Pycaw binding fallback active: {err}")
                self.volume_endpoint = None

    def update_volume(self, pinch_distance: float) -> float:
        """
        Maps pixel distance between Index tip & Thumb tip to Windows Master Volume percentage (0% to 100%).
        """
        # Interpolate distance to percentage
        target_vol = np.interp(pinch_distance, [VOLUME_MIN_DIST, VOLUME_MAX_DIST], [0.0, 100.0])
        target_vol = float(np.clip(target_vol, 0.0, 100.0))

        # Update if difference exceeds threshold to avoid unnecessary audio spam
        if abs(target_vol - self.volume_level) >= VOLUME_CHANGE_STEP:
            self.volume_level = target_vol
            if self.volume_endpoint:
                try:
                    # Pycaw scalar expects float 0.0 to 1.0
                    self.volume_endpoint.SetMasterVolumeLevelScalar(self.volume_level / 100.0, None)
                except Exception as e:
                    logger.error(f"Error setting master volume via Pycaw: {e}")

        return self.volume_level

    def move_cursor(self, index_tip: Tuple[int, int]) -> Tuple[int, int]:
        """
        Maps webcam frame coordinates to monitor resolution with Exponential Moving Average (EMA) smoothing.
        x_mapped = interp(x, [margin_x, frame_w - margin_x], [0, screen_w])
        """
        raw_x, raw_y = index_tip

        # Remap with margins for comfortable reach
        target_x = np.interp(raw_x, [FRAME_MARGIN_X, FRAME_WIDTH - FRAME_MARGIN_X], [0, SCREEN_WIDTH])
        target_y = np.interp(raw_y, [FRAME_MARGIN_Y, FRAME_HEIGHT - FRAME_MARGIN_Y], [0, SCREEN_HEIGHT])

        # Clamp inside screen resolution
        target_x = np.clip(target_x, 0, SCREEN_WIDTH - 1)
        target_y = np.clip(target_y, 0, SCREEN_HEIGHT - 1)

        # Exponential Moving Average (EMA) smoothing algorithm
        # Smooth_X = Alpha * Target + (1 - Alpha) * Previous
        self.curr_x = MOUSE_SMOOTHING_ALPHA * target_x + (1 - MOUSE_SMOOTHING_ALPHA) * self.prev_x
        self.curr_y = MOUSE_SMOOTHING_ALPHA * target_y + (1 - MOUSE_SMOOTHING_ALPHA) * self.prev_y

        # Execute screen movement
        try:
            pyautogui.moveTo(int(self.curr_x), int(self.curr_y))
        except Exception as e:
            logger.error(f"Error moving mouse cursor: {e}")

        self.prev_x, self.prev_y = self.curr_x, self.curr_y
        return int(self.curr_x), int(self.curr_y)

    def trigger_left_click(self) -> bool:
        """Triggers a smooth PyAutoGUI left click with debouncing cooldown."""
        now = time.time()
        if now - self.last_click_time > self.click_cooldown:
            try:
                pyautogui.click()
                self.last_click_time = now
                logger.info("PHYSICAL ACTION: Left Click triggered.")
                return True
            except Exception as e:
                logger.error(f"Error executing left click: {e}")
        return False

    def trigger_right_click(self) -> bool:
        """Triggers a smooth PyAutoGUI right click with debouncing cooldown."""
        now = time.time()
        if now - self.last_click_time > self.click_cooldown:
            try:
                pyautogui.rightClick()
                self.last_click_time = now
                logger.info("PHYSICAL ACTION: Right Click triggered.")
                return True
            except Exception as e:
                logger.error(f"Error executing right click: {e}")
        return False
