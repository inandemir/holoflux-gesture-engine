import unittest
from collections import deque
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as engine


def make_hand(fingers, hand_type="Right", pinch_close=False, thumb_down=False):
    """Creates synthetic 21-point normalized landmarks matching finger states [T, I, M, R, P]."""
    cx, cy = 0.5, 0.5
    pts = [[0.0, 0.0, 0.0] for _ in range(21)]
    pts[0] = [cx, cy + 0.20, 0.0]  # Wrist

    # Thumb
    th_dir = -1.0 if hand_type == "Right" else 1.0
    pts[1] = [cx + th_dir * 0.04, cy + 0.14, 0.0]
    pts[2] = [cx + th_dir * 0.07, cy + 0.09, 0.0]
    pts[3] = [cx + th_dir * (0.11 if fingers[0] else 0.03), cy + 0.05, 0.0]
    if thumb_down:
        pts[4] = [cx + th_dir * 0.14, cy + 0.18, 0.0]
    elif pinch_close:
        pts[4] = [cx - 0.04, cy - 0.14, 0.0]
    else:
        pts[4] = [cx + th_dir * (0.16 if fingers[0] else 0.02), cy + 0.01, 0.0]

    # Index, Middle, Ring, Pinky
    x_offsets = [-0.04, -0.01, 0.02, 0.05]
    for f in range(4):
        base = 5 + f * 4
        ox = x_offsets[f]
        open_f = fingers[f + 1] == 1
        pts[base] = [cx + ox, cy + 0.05, 0.0]
        pts[base + 1] = [cx + ox, cy - 0.02, 0.0]  # PIP
        pts[base + 2] = [cx + ox, cy - (0.08 if open_f else -0.01), 0.0]
        pts[base + 3] = [cx + ox, cy - (0.14 if open_f else -0.05), 0.0]  # TIP

    return pts


class TestGestureEngineV7(unittest.TestCase):
    def test_landmark_stabilizer_zero_drift(self):
        stab = engine.LandmarkStabilizer()
        pts1 = make_hand([1, 1, 1, 1, 1])
        out1 = stab.filter(pts1)
        self.assertEqual(len(out1), 21)

        # Tiny jitter should be dampened
        pts_jitter = [[p[0] + 0.002, p[1] + 0.002, p[2]] for p in pts1]
        out_j = stab.filter(pts_jitter)
        self.assertLess(abs(out_j[8][0] - pts1[8][0]), 0.002)

        # Fast movement should track rapidly (high alpha)
        pts_fast = [[p[0] + 0.25, p[1], p[2]] for p in pts1]
        out_f = stab.filter(pts_fast)
        self.assertGreater(out_f[8][0] - out_j[8][0], 0.20)

    def test_single_hand_gestures(self):
        cases = [
            ([1, 1, 1, 1, 1], False, False, "Açık El"),
            ([0, 0, 0, 0, 0], False, False, "Yumruk"),
            ([0, 1, 1, 0, 0], False, False, "Zafer"),
            ([0, 1, 0, 0, 1], False, False, "Rock"),
            ([1, 1, 0, 0, 1], False, False, "Örümcek Ağı"),
            ([1, 0, 0, 0, 1], False, False, "Shaka"),
            ([0, 0, 0, 0, 1], False, False, "Ağır Çekim"),
            ([0, 1, 1, 1, 1], False, False, "Kalkan"),
            ([1, 0, 0, 0, 0], False, False, "Thumbs Up"),
            ([1, 0, 0, 0, 0], False, True, "Kara Delik"),
            ([1, 1, 0, 0, 0], False, False, "Lazer Silah"),
        ]
        for fingers, pinch, down, expected in cases:
            buf = deque(maxlen=4)
            pts = make_hand(fingers, pinch_close=pinch, thumb_down=down)
            # Feed twice for debounce confirmation
            g, _, _, _ = engine.recognize(pts, "Right", buf)
            g, _, _, _ = engine.recognize(pts, "Right", buf)
            self.assertIn(expected, g, f"Expected '{expected}' for {fingers}, got '{g}'")

    def test_motion_tracker_air_swipes(self):
        mt = engine.MotionTracker(window_sec=0.4, min_displacement=0.22, cooldown=0.5)
        # Moving right in mirrored view (raw x decreases)
        self.assertIsNone(mt.update(0.75, 0.50, now=1.00))
        self.assertIsNone(mt.update(0.60, 0.50, now=1.08))
        sw = mt.update(0.45, 0.50, now=1.16)
        self.assertEqual(sw, "swipe_right")

        # After cooldown, swipe left (raw x increases)
        self.assertIsNone(mt.update(0.30, 0.50, now=2.00))
        self.assertIsNone(mt.update(0.48, 0.50, now=2.08))
        sw2 = mt.update(0.62, 0.50, now=2.16)
        self.assertEqual(sw2, "swipe_left")

    def test_flask_api_endpoints(self):
        client = engine.app.test_client()
        r_home = client.get("/")
        self.assertEqual(r_home.status_code, 200)
        self.assertIn(b"HOLOFLUX", r_home.data)

        r_info = client.get("/api/info")
        self.assertEqual(r_info.status_code, 200)
        info = r_info.get_json()
        self.assertEqual(info["version"], "7.1.0")
        self.assertIn("os_control", info)

        r_mac = client.get("/api/macros")
        self.assertEqual(r_mac.status_code, 200)
        self.assertIn("macros", r_mac.get_json())

        r_tog = client.post("/api/os_control", json={"toggle": "presentation_mode"})
        self.assertEqual(r_tog.status_code, 200)
        self.assertTrue(r_tog.get_json()["presentation_mode"])
        # Restore off
        client.post("/api/os_control", json={"toggle": "presentation_mode"})

    def test_aspect_ratio_preservation_desktop_and_mobile(self):
        import numpy as np
        state = engine.ConnState()
        # 16:9 Desktop frame
        frm_16_9 = np.zeros((720, 1280, 3), dtype=np.uint8)
        res_d = engine.process_bgr_frame(frm_16_9, state)
        self.assertAlmostEqual(res_d["frame_aspect"], 1280 / 720, places=2)
        # 9:16 Portrait Mobile frame
        frm_9_16 = np.zeros((1280, 720, 3), dtype=np.uint8)
        res_m = engine.process_bgr_frame(frm_9_16, state)
        self.assertAlmostEqual(res_m["frame_aspect"], 720 / 1280, places=2)


if __name__ == "__main__":
    unittest.main()
