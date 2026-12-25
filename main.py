import cv2
import sys
import time
import numpy as np
from typing import Tuple
from config import CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT, WEB_PORT
from logger import logger
from hand_tracker import HandTracker
from gesture_analyzer import GestureAnalyzer
from system_controller import SystemController
from hud_visualizer import HUDVisualizer
from web_stream import WebStreamServer

class AnimatedDemoCameraFeed:
    """Fallback demo feed if no webcam or stream source emits frames."""
    def __init__(self, width=FRAME_WIDTH, height=FRAME_HEIGHT):
        self.width = width
        self.height = height

    def read(self) -> Tuple[bool, np.ndarray]:
        frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        frame[:, :] = (20, 24, 36)
        for x in range(0, self.width, 40):
            cv2.line(frame, (x, 0), (x, self.height), (30, 36, 50), 1)
        for y in range(0, self.height, 40):
            cv2.line(frame, (0, y), (self.width, y), (30, 36, 50), 1)

        cv2.putText(frame, "SANAL DEMO KAMERA MODU", (self.width // 2 - 200, 45),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 242, 254), 2, cv2.LINE_AA)
        return True, frame

    def isOpened(self):
        return True

    def release(self):
        pass


class GestureRecognitionEngine:
    """
    Main Engine orchestrating Mobile Phone Web Capture (/api/upload_frame),
    OBS Virtual Camera, Dual-Hand Landmark Extraction, Mathematical Gesture Analysis,
    Physical OS Actions, HUD Visualization, and Port 8009 Web Dashboard Streaming.
    """
    def __init__(self):
        logger.info("HoloFlux Gesture Engine başlatılıyor...")

        self.tracker = HandTracker()
        self.analyzer = GestureAnalyzer()
        self.controller = SystemController()
        self.hud = HUDVisualizer()
        self.web_server = WebStreamServer(port=WEB_PORT)

        self.cap, self.is_virtual = self._init_camera(CAMERA_INDEX)
        self.is_running = False

    def _init_camera(self, primary_index: int = 0):
        """Initializes fallback local/virtual camera if mobile phone upload is not active."""
        for cam_idx in range(5):
            for backend in [cv2.CAP_DSHOW, cv2.CAP_ANY, cv2.CAP_MSMF]:
                try:
                    cap = cv2.VideoCapture(cam_idx, backend)
                    if cap.isOpened():
                        ret, frame = cap.read()
                        if ret and frame is not None and frame.size > 0:
                            h, w = frame.shape[:2]
                            logger.info(f"Kamera Bağlandı! Index: {cam_idx}, Resolution: {w}x{h}")
                            return cap, False
                        cap.release()
                except Exception:
                    pass

        logger.warning("Fiziksel kamera bulunamadı. Mobil Telefon Yükleme & Sanal Mod bekleniyor.")
        return AnimatedDemoCameraFeed(), True

    def run(self):
        """Starts main processing loop."""
        self.is_running = True
        self.web_server.start()

        logger.info("=========================================================")
        logger.info(" GESTURE RECOGNITION ENGINE RUNNING ")
        logger.info(f" Local Web Dashboard & Stream: http://localhost:{WEB_PORT}")
        logger.info("=========================================================")

        try:
            while self.is_running:
                # 1. Priority 1: Check if mobile phone camera frame was uploaded via Web Browser!
                has_phone_frame, phone_frame = self.web_server.get_latest_phone_frame()
                
                if has_phone_frame and phone_frame is not None:
                    frame = phone_frame
                    is_from_phone = True
                else:
                    # Priority 2: Fallback to local webcam / OBS virtual camera / Demo
                    if self.cap and self.cap.isOpened():
                        success, frame = self.cap.read()
                        if not success or frame is None:
                            time.sleep(0.02)
                            continue
                    else:
                        time.sleep(0.02)
                        continue
                    is_from_phone = False

                if not is_from_phone and not self.is_virtual:
                    # Mirror frame horizontally for physical webcam
                    frame = cv2.flip(frame, 1)
                    
                # Normalize frame to target 1280x720 resolution for uniform processing
                h, w = frame.shape[:2]
                if w != FRAME_WIDTH or h != FRAME_HEIGHT:
                    frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT), interpolation=cv2.INTER_LINEAR)

                # 2. Hand Tracking & Landmark Extraction (MediaPipe)
                frame, hands_data = self.tracker.process_frame(frame)
                fps = self.tracker.get_fps()

                hands_gestures = []
                active_gesture_names = []
                cursor_target_pos = None

                # 3. Process each detected hand
                for hand in hands_data:
                    # Mathematical gesture analysis
                    gesture = self.analyzer.recognize_gesture(hand)
                    g_name = gesture['name']
                    
                    hands_gestures.append({
                        'hand_type': hand['hand_type'],
                        'gesture': gesture
                    })
                    active_gesture_names.append(f"{hand['hand_type']}: {g_name}")

                    # 4. PHYSICAL ACTION DISPATCHING (Volume & Cursor)
                    if "Pinch" in g_name or "Volume" in g_name:
                        pinch_dist = gesture['pinch_distance']
                        self.controller.update_volume(pinch_dist)

                    elif "Pointer" in g_name:
                        index_tip = gesture['index_tip']
                        cursor_target_pos = self.controller.move_cursor(index_tip)

                    elif "Left Click" in g_name:
                        index_tip = gesture['index_tip']
                        cursor_target_pos = self.controller.move_cursor(index_tip)
                        self.controller.trigger_left_click()

                    elif "Right Click" in g_name:
                        index_tip = gesture['index_tip']
                        cursor_target_pos = self.controller.move_cursor(index_tip)
                        self.controller.trigger_right_click()

                # 5. DRAW HAND SKELETON & NEON JOINTS
                self.hud.draw_skeleton(frame, hands_data)

                # 6. RENDER HUD OVERLAY (FPS, Volume Bar, Telemetry)
                current_vol = self.controller.volume_level
                frame = self.hud.draw_hud(frame, fps, hands_gestures, current_vol, cursor_target_pos)

                # 7. UPDATE WEB STREAM ON PORT 8009
                self.web_server.update_frame_and_telemetry(
                    frame=frame,
                    fps=fps,
                    hands_count=len(hands_data),
                    volume_level=current_vol,
                    active_gestures=active_gesture_names
                )

                # 8. DISPLAY LOCAL OPENCV WINDOW (if GUI environment available)
                try:
                    cv2.imshow("HoloFlux Gesture Engine HUD", frame)
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q') or key == 27:
                        logger.info("Çıkış tuşuna basıldı. Kapatılıyor...")
                        break
                except Exception:
                    time.sleep(0.02)

        except KeyboardInterrupt:
            logger.info("Klavye kesintisi (Ctrl+C). Çıkılıyor...")
        except Exception as e:
            logger.error(f"Ana döngüde beklenmeyen hata: {e}", exc_info=True)
        finally:
            self.shutdown()

    def shutdown(self):
        """Clean resource release."""
        self.is_running = False
        if hasattr(self, 'cap') and self.cap:
            self.cap.release()
        try:
            cv2.destroyAllWindows()
        except Exception:
            pass
        if hasattr(self, 'tracker'):
            self.tracker.close()
        logger.info("Sistem kapatılması tamamlandı.")

if __name__ == "__main__":
    engine = GestureRecognitionEngine()
    engine.run()
