import cv2
import mediapipe as mp
import time
from typing import List, Dict, Tuple, Optional
from config import MAX_NUM_HANDS, MIN_DETECTION_CONFIDENCE, MIN_TRACKING_CONFIDENCE
from logger import logger

class HandTracker:
    """
    Object-Oriented Hand Tracker wrapper utilizing Google MediaPipe Hands API.
    Supports multi-hand detection (Left/Right), coordinate conversion, bounding box extraction,
    and performance (FPS) measurement.
    """
    def __init__(self):
        try:
            self.mp_hands = mp.solutions.hands
            self.mp_draw = mp.solutions.drawing_utils
            self.mp_styles = mp.solutions.drawing_styles
            
            self.hands = self.mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=MAX_NUM_HANDS,
                min_detection_confidence=MIN_DETECTION_CONFIDENCE,
                min_tracking_confidence=MIN_TRACKING_CONFIDENCE
            )
            
            self.prev_frame_time = 0
            self.curr_frame_time = 0
            self.fps = 0.0
            self.results = None
            logger.info("MediaPipe HandTracker initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize HandTracker: {e}", exc_info=True)
            raise

    def process_frame(self, frame: cv2.Mat) -> Tuple[cv2.Mat, List[Dict]]:
        """
        Processes an incoming BGR frame:
        1. Calculates FPS.
        2. Converts frame to RGB for MediaPipe processing.
        3. Extracts hand landmarks, pixel coordinates, bounding boxes, and handedness.
        """
        # Calculate real-time FPS
        self.curr_frame_time = time.time()
        time_diff = self.curr_frame_time - self.prev_frame_time
        if time_diff > 0:
            self.fps = 1.0 / time_diff
        self.prev_frame_time = self.curr_frame_time

        # MediaPipe expects RGB format
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        try:
            self.results = self.hands.process(rgb_frame)
        except Exception as e:
            logger.error(f"Error during MediaPipe hands processing: {e}")
            return frame, []

        hands_data = []
        h, w, _ = frame.shape

        if self.results and self.results.multi_hand_landmarks and self.results.multi_handedness:
            for hand_landmarks, handedness in zip(self.results.multi_hand_landmarks, self.results.multi_handedness):
                # MediaPipe handedness label ('Left' / 'Right')
                hand_type = handedness.classification[0].label
                confidence = handedness.classification[0].score

                landmarks_list = []
                x_coords = []
                y_coords = []

                for idx, lm in enumerate(hand_landmarks.landmark):
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    landmarks_list.append({
                        'id': idx,
                        'x': cx,
                        'y': cy,
                        'z': lm.z,
                        'norm_x': lm.x,
                        'norm_y': lm.y,
                        'norm_z': lm.z
                    })
                    x_coords.append(cx)
                    y_coords.append(cy)

                # Bounding Box calculation
                x_min, x_max = min(x_coords), max(x_coords)
                y_min, y_max = min(y_coords), max(y_coords)
                bbox = (x_min - 15, y_min - 15, x_max - x_min + 30, y_max - y_min + 30)

                # Center of palm calculation (using Wrist #0 and Middle MCP #9)
                center_x = (landmarks_list[0]['x'] + landmarks_list[9]['x']) // 2
                center_y = (landmarks_list[0]['y'] + landmarks_list[9]['y']) // 2

                hands_data.append({
                    'hand_type': hand_type,
                    'confidence': confidence,
                    'landmarks': landmarks_list,
                    'raw_landmarks': hand_landmarks,
                    'bbox': bbox,
                    'center': (center_x, center_y)
                })

        return frame, hands_data

    def get_fps(self) -> float:
        """Returns current FPS."""
        return self.fps

    def close(self):
        """Release MediaPipe resources cleanly."""
        if hasattr(self, 'hands') and self.hands:
            self.hands.close()
            logger.info("MediaPipe HandTracker resources released.")
