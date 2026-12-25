import numpy as np
import math
from typing import List, Dict, Tuple, Optional
from logger import logger

class GestureAnalyzer:
    """
    Mathematical Gesture Analyzer.
    Provides vector geometry computations (Euclidean distance, 3D vector angles)
    and robust gesture state classification.
    """
    
    # Landmark Indices based on MediaPipe Hand Model:
    # Wrist = 0
    # Thumb: MCP=2, IP=3, TIP=4
    # Index: MCP=5, PIP=6, DIP=7, TIP=8
    # Middle: MCP=9, PIP=10, DIP=11, TIP=12
    # Ring: MCP=13, PIP=14, DIP=15, TIP=16
    # Pinky: MCP=17, PIP=18, DIP=19, TIP=20

    @staticmethod
    def calculate_distance(p1: Tuple[int, int], p2: Tuple[int, int]) -> float:
        """Calculates 2D Euclidean distance between two pixel coordinates."""
        return math.hypot(p2[0] - p1[0], p2[1] - p1[1])

    @staticmethod
    def calculate_distance_3d(p1: Dict, p2: Dict) -> float:
        """Calculates normalized 3D Euclidean distance using norm_x, norm_y, norm_z."""
        dx = p2['norm_x'] - p1['norm_x']
        dy = p2['norm_y'] - p1['norm_y']
        dz = p2['norm_z'] - p1['norm_z']
        return math.sqrt(dx*dx + dy*dy + dz*dz)

    @staticmethod
    def calculate_angle_3d(a: Dict, b: Dict, c: Dict) -> float:
        """
        Calculates 3D angle (in degrees) formed at joint 'b' by points 'a', 'b', 'c'.
        Uses dot product of vectors BA and BC:
        theta = arccos((BA . BC) / (|BA| * |BC|))
        """
        ba = np.array([a['norm_x'] - b['norm_x'], a['norm_y'] - b['norm_y'], a['norm_z'] - b['norm_z']])
        bc = np.array([c['norm_x'] - b['norm_x'], c['norm_y'] - b['norm_y'], c['norm_z'] - b['norm_z']])

        norm_ba = np.linalg.norm(ba)
        norm_bc = np.linalg.norm(bc)

        if norm_ba == 0 or norm_bc == 0:
            return 0.0

        cosine_angle = np.dot(ba, bc) / (norm_ba * norm_bc)
        cosine_angle = np.clip(cosine_angle, -1.0, 1.0)

        angle = np.arccos(cosine_angle)
        return math.degrees(angle)

    def get_finger_states(self, landmarks: List[Dict], hand_type: str) -> List[int]:
        """
        Determines open/closed state for each finger [Thumb, Index, Middle, Ring, Pinky].
        1 = Extended / Open, 0 = Flexed / Closed.
        
        Geometric Rules:
        - Thumb: Checks relative X coordinate of Thumb Tip (#4) vs Thumb IP (#3) / MCP (#2) based on Handedness (Left/Right).
        - Four Fingers: Compares Finger Tip Y coordinate vs Finger PIP joint Y coordinate.
        """
        if len(landmarks) < 21:
            return [0, 0, 0, 0, 0]

        fingers = []

        # Thumb logic considering hand orientation (Left vs Right)
        # For Right hand, extended thumb point is further left (smaller X) than MCP in mirrored camera view.
        thumb_tip = landmarks[4]
        thumb_ip = landmarks[3]
        thumb_mcp = landmarks[2]

        # Calculate thumb vector distance relative to wrist
        wrist = landmarks[0]
        thumb_dist = self.calculate_distance((thumb_tip['x'], thumb_tip['y']), (wrist['x'], wrist['y']))
        mcp_dist = self.calculate_distance((thumb_mcp['x'], thumb_mcp['y']), (wrist['x'], wrist['y']))

        if hand_type == "Right":
            is_thumb_open = thumb_tip['x'] < thumb_ip['x'] and thumb_dist > mcp_dist
        else:
            is_thumb_open = thumb_tip['x'] > thumb_ip['x'] and thumb_dist > mcp_dist
            
        fingers.append(1 if is_thumb_open else 0)

        # 4 Fingers (Index=8, Middle=12, Ring=16, Pinky=20)
        finger_tip_ids = [8, 12, 16, 20]
        finger_pip_ids = [6, 10, 14, 18]

        for tip_id, pip_id in zip(finger_tip_ids, finger_pip_ids):
            # Tip Y coordinate smaller than PIP Y coordinate means finger is pointing upwards / extended
            if landmarks[tip_id]['y'] < landmarks[pip_id]['y']:
                fingers.append(1)
            else:
                fingers.append(0)

        return fingers

    def recognize_gesture(self, hand_data: Dict) -> Dict:
        """
        Classifies current hand pose into discrete gesture types and extracts action metrics.
        Returns dictionary with:
        - 'name': String gesture name
        - 'fingers': List[int] finger states
        - 'pinch_distance': float distance between Index Tip and Thumb Tip
        - 'middle_pinch_distance': float distance between Middle Tip and Thumb Tip
        """
        landmarks = hand_data['landmarks']
        hand_type = hand_data['hand_type']

        fingers = self.get_finger_states(landmarks, hand_type)
        
        # Primary key points
        thumb_tip = (landmarks[4]['x'], landmarks[4]['y'])
        index_tip = (landmarks[8]['x'], landmarks[8]['y'])
        middle_tip = (landmarks[12]['x'], landmarks[12]['y'])

        # Distances for interactive triggers
        pinch_dist = self.calculate_distance(thumb_tip, index_tip)
        middle_pinch_dist = self.calculate_distance(thumb_tip, middle_tip)

        gesture_name = "Unknown"

        # 1. PINCH / VOLUME CONTROL: Thumb and Index tips close (< 35px) while Middle, Ring, Pinky extended or neutral
        if pinch_dist < 35 and (fingers[2] == 1 or fingers[3] == 1 or fingers[4] == 1):
            gesture_name = "Pinch (Volume Control)"

        # 2. CLICK / DOUBLE PINCH: Index Tip & Thumb Tip close while Middle/Ring/Pinky closed
        elif pinch_dist < 30 and fingers[2] == 0 and fingers[3] == 0:
            gesture_name = "Left Click (Pinch)"

        elif middle_pinch_dist < 30 and fingers[1] == 1 and fingers[3] == 0:
            gesture_name = "Right Click (Pinch)"

        # 3. POINTER / MOUSE MOVE: Index extended [0, 1, 0, 0, 0] or [1, 1, 0, 0, 0]
        elif (fingers == [0, 1, 0, 0, 0] or fingers == [1, 1, 0, 0, 0]) and pinch_dist > 45:
            gesture_name = "Pointer (Mouse Mode)"

        # 4. PEACE / VICTORY: Index & Middle extended [0, 1, 1, 0, 0] or [1, 1, 1, 0, 0]
        elif (fingers == [0, 1, 1, 0, 0] or fingers == [1, 1, 1, 0, 0]) and pinch_dist > 45:
            gesture_name = "Peace / Victory"

        # 5. FIST: All fingers closed [0, 0, 0, 0, 0]
        elif fingers == [0, 0, 0, 0, 0]:
            gesture_name = "Fist (Pause)"

        # 6. OPEN PALM: All fingers open [1, 1, 1, 1, 1]
        elif fingers == [1, 1, 1, 1, 1]:
            gesture_name = "Open Palm (Active)"

        # 7. ROCK / HEAVY METAL: Index & Pinky extended [0, 1, 0, 0, 1] or [1, 1, 0, 0, 1]
        elif fingers[1] == 1 and fingers[4] == 1 and fingers[2] == 0 and fingers[3] == 0:
            gesture_name = "Rock Sign"

        # 8. OK SIGN: Pinch between Thumb & Index, while Middle, Ring, Pinky open
        elif pinch_dist < 35 and fingers[2] == 1 and fingers[3] == 1 and fingers[4] == 1:
            gesture_name = "OK Sign"

        # 9. THUMBS UP / DOWN
        elif fingers == [1, 0, 0, 0, 0]:
            if landmarks[4]['y'] < landmarks[2]['y']:
                gesture_name = "Thumbs Up"
            else:
                gesture_name = "Thumbs Down"

        return {
            'name': gesture_name,
            'fingers': fingers,
            'pinch_distance': pinch_dist,
            'middle_pinch_distance': middle_pinch_dist,
            'index_tip': index_tip,
            'thumb_tip': thumb_tip
        }
