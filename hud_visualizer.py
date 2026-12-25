import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional
from config import (
    COLOR_BG_PANEL, COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY,
    COLOR_NEON_CYAN, COLOR_NEON_PURPLE, COLOR_EMERALD, COLOR_CRIMSON,
    COLOR_AMBER, COLOR_JOINT, COLOR_CONNECTION
)

class HUDVisualizer:
    """
    Renders a modern, glassmorphic HUD overlay on OpenCV frames:
    - Glowing Hand Skeleton & Custom Joint Rendering
    - Top Glass Header Panel with real-time FPS Badge
    - Dynamic Interactive Volume Meter Bar
    - Detected Gestures & Hand Telemetry Cards
    - Mouse Pointer Target Crosshair
    """
    
    # MediaPipe Hand Skeleton connections (21 landmarks)
    HAND_CONNECTIONS = [
        (0, 1), (1, 2), (2, 3), (3, 4),        # Thumb
        (0, 5), (5, 6), (6, 7), (7, 8),        # Index
        (5, 9), (9, 10), (10, 11), (11, 12),   # Middle
        (9, 13), (13, 14), (14, 15), (15, 16), # Ring
        (13, 17), (17, 18), (18, 19), (19, 20),# Pinky
        (0, 17)                                # Palm Base
    ]

    @staticmethod
    def create_overlay(frame: cv2.Mat, alpha: float = 0.6) -> cv2.Mat:
        """Helper to create a blitted transparent overlay."""
        return frame.copy()

    def draw_skeleton(self, frame: cv2.Mat, hands_data: List[Dict]):
        """Draws custom neon hand skeleton nodes and glowing connection lines."""
        for hand in hands_data:
            landmarks = hand['landmarks']
            hand_type = hand['hand_type']
            
            # Select color scheme based on Left / Right hand
            conn_color = COLOR_NEON_CYAN if hand_type == "Right" else COLOR_NEON_PURPLE
            
            # Draw Connections
            for start_idx, end_idx in self.HAND_CONNECTIONS:
                pt1 = (landmarks[start_idx]['x'], landmarks[start_idx]['y'])
                pt2 = (landmarks[end_idx]['x'], landmarks[end_idx]['y'])
                cv2.line(frame, pt1, pt2, conn_color, 2, cv2.LINE_AA)

            # Draw Joints
            for lm in landmarks:
                cx, cy = lm['x'], lm['y']
                # Outer glow
                cv2.circle(frame, (cx, cy), 6, conn_color, -1, cv2.LINE_AA)
                # Inner core
                cv2.circle(frame, (cx, cy), 3, (255, 255, 255), -1, cv2.LINE_AA)

            # Draw Bounding Box with rounded style corners
            x, y, w, h = hand['bbox']
            cv2.rectangle(frame, (x, y), (x + w, y + h), conn_color, 1, cv2.LINE_AA)
            
            # Label Hand Side (Sağ / Sol)
            side_label = f"{'SAG' if hand_type == 'Right' else 'SOL'} EL ({int(hand['confidence']*100)}%)"
            cv2.putText(frame, side_label, (x, max(y - 10, 20)), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, conn_color, 2, cv2.LINE_AA)

    def draw_hud(self, frame: cv2.Mat, fps: float, hands_gestures: List[Dict], volume_level: float, cursor_pos: Optional[Tuple[int, int]] = None) -> cv2.Mat:
        """Main HUD renderer composing all overlay layers onto the frame."""
        h, w, _ = frame.shape
        overlay = frame.copy()

        # ----------------------------------------------------
        # 1. TOP HEADER GLASS PANEL
        # ----------------------------------------------------
        panel_h = 60
        cv2.rectangle(overlay, (0, 0), (w, panel_h), COLOR_BG_PANEL, -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

        # Title
        cv2.putText(frame, "HOLOFLUX GESTURE ENGINE", (20, 38),
                    cv2.FONT_HERSHEY_DUPLEX, 0.7, COLOR_TEXT_PRIMARY, 2, cv2.LINE_AA)

        # FPS Badge logic
        fps_color = COLOR_EMERALD if fps >= 30 else (COLOR_AMBER if fps >= 15 else COLOR_CRIMSON)
        fps_str = f"FPS: {fps:.1f}"
        
        # FPS Background Pill
        cv2.rectangle(frame, (w - 150, 12), (w - 20, 48), COLOR_BG_PANEL, -1)
        cv2.rectangle(frame, (w - 150, 12), (w - 20, 48), fps_color, 2)
        cv2.putText(frame, fps_str, (w - 138, 37),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, fps_color, 2, cv2.LINE_AA)

        # ----------------------------------------------------
        # 2. VOLUME BAR HUD (Right Side)
        # ----------------------------------------------------
        bar_x = w - 60
        bar_y_start = 120
        bar_h = 350
        bar_w = 30

        # Background Bar Panel
        cv2.rectangle(frame, (bar_x - 10, bar_y_start - 25), (bar_x + bar_w + 10, bar_y_start + bar_h + 35), COLOR_BG_PANEL, -1)
        cv2.rectangle(frame, (bar_x, bar_y_start), (bar_x + bar_w, bar_y_start + bar_h), COLOR_TEXT_SECONDARY, 2)

        # Filled portion calculated from bottom to top
        fill_h = int((volume_level / 100.0) * bar_h)
        fill_y = bar_y_start + bar_h - fill_h

        # Dynamic Gradient / Color based on Volume Level
        vol_color = COLOR_NEON_CYAN if volume_level < 70 else (COLOR_AMBER if volume_level < 90 else COLOR_CRIMSON)
        cv2.rectangle(frame, (bar_x + 2, fill_y), (bar_x + bar_w - 2, bar_y_start + bar_h - 2), vol_color, -1)

        # Volume Text Label
        cv2.putText(frame, f"{int(volume_level)}%", (bar_x - 5, bar_y_start + bar_h + 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, COLOR_TEXT_PRIMARY, 2, cv2.LINE_AA)
        cv2.putText(frame, "SES", (bar_x, bar_y_start - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, COLOR_TEXT_SECONDARY, 1, cv2.LINE_AA)

        # ----------------------------------------------------
        # 3. HAND TELEMETRY & GESTURE CARDS (Bottom Left)
        # ----------------------------------------------------
        card_y = h - 140
        card_w = 420
        card_h = 120

        # Translucent Panel
        overlay_card = frame.copy()
        cv2.rectangle(overlay_card, (15, card_y), (15 + card_w, card_y + card_h), COLOR_BG_PANEL, -1)
        cv2.addWeighted(overlay_card, 0.75, frame, 0.25, 0, frame)
        cv2.rectangle(frame, (15, card_y), (15 + card_w, card_y + card_h), COLOR_NEON_CYAN, 1)

        cv2.putText(frame, "AKTIF JEST VE TELEMETRI", (30, card_y + 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLOR_TEXT_SECONDARY, 1, cv2.LINE_AA)

        if not hands_gestures:
            cv2.putText(frame, "El Algilanmadi (Bekleniyor...)", (30, card_y + 65),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, COLOR_TEXT_SECONDARY, 2, cv2.LINE_AA)
        else:
            line_offset = 0
            for idx, gdata in enumerate(hands_gestures):
                g_name = gdata['gesture']['name']
                h_side = gdata['hand_type']
                pinch_d = gdata['gesture']['pinch_distance']
                
                badge_text = f"[{'SAG' if h_side == 'Right' else 'SOL'}] {g_name}"
                cv2.putText(frame, badge_text, (30, card_y + 60 + line_offset),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLOR_EMERALD, 2, cv2.LINE_AA)
                
                metrics_text = f"Pinch: {int(pinch_d)}px | Parmaklar: {gdata['gesture']['fingers']}"
                cv2.putText(frame, metrics_text, (30, card_y + 85 + line_offset),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, COLOR_TEXT_PRIMARY, 1, cv2.LINE_AA)
                line_offset += 40

        # ----------------------------------------------------
        # 4. MOUSE POINTER TARGET CROSSHAIR (If active)
        # ----------------------------------------------------
        if cursor_pos:
            cx, cy = cursor_pos
            cv2.circle(frame, (cx, cy), 12, COLOR_EMERALD, 2, cv2.LINE_AA)
            cv2.circle(frame, (cx, cy), 3, COLOR_EMERALD, -1, cv2.LINE_AA)
            cv2.line(frame, (cx - 18, cy), (cx + 18, cy), COLOR_EMERALD, 1, cv2.LINE_AA)
            cv2.line(frame, (cx, cy - 18), (cx, cy + 18), COLOR_EMERALD, 1, cv2.LINE_AA)

        return frame
