"""
HoloFlux Gesture Engine v7.1 (Zero-Drift & Air-Synth Edition)
---------------------------------------------------------------------------
- ZERO-DRIFT SKELETON:
  * Velocity-Adaptive 1-Euro / EMA Landmark Stabilizer on Backend
  * Backpressure-Locked WebSocket Frame Streaming (~18ms latency)
  * Exact Aspect-Ratio Crop Mapping (object-fit: cover geometry) + 60 FPS Lerp
- DYNAMIC AIR-SWIPE ENGINE:
  * Sliding Trajectory Velocity Analyzer (Swipe Left / Right / Up / Down)
- 8 INTERACTIVE 60 FPS SCENES:
  * 🌌 Cosmic Field, 💻 Matrix Rain, 🔥 Firestorm, 🌊 Ocean Ripples,
    🏙️ Neon City, 🧬 Quantum Neural Net, 🧊 3D Holo-Morph (900+ 3D Particles:
    Sphere, DNA Helix, Saturn Rings, Torus, Hypercube), 🎹 Air Synth (8-Key
    Holographic Air Piano + Continuous Virtual Theremin + Live Oscilloscope!)
- PROCEDURAL POLYPHONIC WEB AUDIO SYNTHESIZER & STEREO AMBIENT AUDIO
- PRODUCTIVITY & OS AUTOMATION SUITE:
  * Mouse EMA Control, Pinch Volume, Scroll, Presentation Slide Controller,
    Media Player Controller (Play/Pause/Next/Prev), Custom Gesture Macros!
- BILINGUAL UI (TR / EN) + LIVE TELEMETRY SPARKLINE + 8 AI-THEMED SKINS
"""

import cv2
import numpy as np
import mediapipe as mp
import math
import time
import json
import sys
import os
import socket
import base64
import logging
import threading
from collections import deque, Counter
from flask import Flask, jsonify, request, send_from_directory
from flask_sock import Sock

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)

# ── Logging ────────────────────────────────────────────────────────────────
logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)
log = logging.getLogger("GestureEngineV7")
logging.getLogger("werkzeug").setLevel(logging.ERROR)

# ── MediaPipe Hands (Precision Complexity-1 + Aspect-Preserving Input) ─────
HANDS = mp.solutions.hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    model_complexity=1,
    min_detection_confidence=0.58,
    min_tracking_confidence=0.52
)
HANDS_LOCK = threading.Lock()
log.info("MediaPipe Hands v7.1 (Precision Zero-Drift) başlatıldı.")

# ── Windows Master Volume (Pycaw) ──────────────────────────────────────────
VOL_EP = None
try:
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    speakers = AudioUtilities.GetSpeakers()
    if hasattr(speakers, "EndpointVolume"):
        VOL_EP = speakers.EndpointVolume
    else:
        iface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        VOL_EP = iface.QueryInterface(IAudioEndpointVolume)
except Exception as e:
    log.warning(f"Pycaw ses devre dışı (Simülasyon modu): {e}")

_sim_vol = 50.0

def get_vol() -> float:
    global _sim_vol
    try:
        if VOL_EP:
            return float(VOL_EP.GetMasterVolumeLevelScalar() * 100.0)
    except Exception:
        pass
    return _sim_vol

def set_vol(pct: float):
    global _sim_vol
    _sim_vol = float(np.clip(pct, 0.0, 100.0))
    try:
        if VOL_EP:
            VOL_EP.SetMasterVolumeLevelScalar(float(_sim_vol / 100.0), None)
    except Exception:
        pass

# ── OS Mouse, Media, Presentation & Macro Controller (PyAutoGUI) ───────────
import pyautogui
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.0
SW, SH = pyautogui.size()
_mx, _my = SW // 2, SH // 2
_lc = 0.0
_sc = 0.0
_macro_cd = 0.0

OS_CONTROL_SETTINGS = {
    "mouse_enabled": False,
    "volume_enabled": True,
    "scroll_enabled": False,
    "presentation_mode": False,
    "media_mode": False,
    "macros_enabled": False
}

# Custom Gesture -> OS Action Macros (Editable via API & UI)
CUSTOM_MACROS = {
    "Thumbs Up 👍": "copy",
    "Rock 🤘": "playpause",
    "OK Portal 👌": "screenshot",
    "Shaka 🤙": "next_tab"
}

MACRO_ACTIONS = {
    "none": ("Devre Dışı / None", lambda: None),
    "copy": ("Kopyala (Ctrl+C)", lambda: pyautogui.hotkey("ctrl", "c")),
    "paste": ("Yapıştır (Ctrl+V)", lambda: pyautogui.hotkey("ctrl", "v")),
    "screenshot": ("Ekran Görüntüsü (Win+Shift+S)", lambda: pyautogui.hotkey("win", "shift", "s")),
    "playpause": ("Medya Oynat/Duraklat", lambda: pyautogui.press("playpause")),
    "mute": ("Sesi Kapat/Aç (Mute)", lambda: pyautogui.press("volumemute")),
    "next_tab": ("Sonraki Sekme (Ctrl+Tab)", lambda: pyautogui.hotkey("ctrl", "tab")),
    "alt_tab": ("Pencere Değiştir (Alt+Tab)", lambda: pyautogui.hotkey("alt", "tab"))
}

def move_mouse(nx: float, ny: float, margin: float = 0.12):
    global _mx, _my
    if not OS_CONTROL_SETTINGS["mouse_enabled"]:
        return
    tx = np.interp(1.0 - nx, [margin, 1.0 - margin], [0, SW])
    ty = np.interp(ny, [margin, 1.0 - margin], [0, SH])
    _mx = 0.32 * tx + 0.68 * _mx
    _my = 0.32 * ty + 0.68 * _my
    try:
        pyautogui.moveTo(int(_mx), int(_my))
    except Exception:
        pass

def trigger_click(right: bool = False):
    global _lc
    if not OS_CONTROL_SETTINGS["mouse_enabled"]:
        return
    if time.time() - _lc > 0.38:
        try:
            if right:
                pyautogui.rightClick()
            else:
                pyautogui.click()
            _lc = time.time()
        except Exception:
            pass

def trigger_scroll(ny: float):
    global _sc
    if not OS_CONTROL_SETTINGS["scroll_enabled"]:
        return
    if time.time() - _sc > 0.10:
        try:
            delta = int((0.5 - ny) * 260)
            if abs(delta) > 20:
                pyautogui.scroll(delta)
                _sc = time.time()
        except Exception:
            pass

def execute_swipe_os_action(swipe_dir: str) -> str:
    """Dispatches swipe motion to Presentation or Media OS controls if enabled."""
    if not swipe_dir:
        return ""
    try:
        if OS_CONTROL_SETTINGS["presentation_mode"]:
            if swipe_dir == "swipe_left":
                pyautogui.press("right")
                return "Slide Next →"
            elif swipe_dir == "swipe_right":
                pyautogui.press("left")
                return "← Slide Prev"
            elif swipe_dir == "swipe_up":
                pyautogui.press("f5")
                return "Start Presentation"
        if OS_CONTROL_SETTINGS["media_mode"]:
            if swipe_dir == "swipe_left":
                pyautogui.press("nexttrack")
                return "Media Next ⏭️"
            elif swipe_dir == "swipe_right":
                pyautogui.press("prevtrack")
                return "⏮️ Media Prev"
            elif swipe_dir == "swipe_up":
                pyautogui.press("volumeup")
                return "Vol Up 🔊"
            elif swipe_dir == "swipe_down":
                pyautogui.press("volumedown")
                return "Vol Down 🔉"
    except Exception as e:
        log.warning(f"Swipe OS aksiyon hatası: {e}")
    return ""

def execute_custom_macro(gesture_name: str) -> str:
    """Executes user-configured OS keyboard macro for a gesture with cooldown."""
    global _macro_cd
    if not OS_CONTROL_SETTINGS["macros_enabled"]:
        return ""
    action_key = CUSTOM_MACROS.get(gesture_name)
    if not action_key or action_key == "none" or action_key not in MACRO_ACTIONS:
        return ""
    now = time.time()
    if now - _macro_cd < 1.25:
        return ""
    try:
        label, fn = MACRO_ACTIONS[action_key]
        fn()
        _macro_cd = now
        return label
    except Exception as e:
        log.warning(f"Makro yürütme hatası ({action_key}): {e}")
        return ""

# ── Velocity-Adaptive Landmark Stabilizer (1-Euro Inspired) ────────────────
class LandmarkStabilizer:
    """
    Eliminates micro-jitter when stationary while snapping instantly during
    fast hand motions (velocity-adaptive alpha).
    """
    def __init__(self):
        self.prev_lms = None
        self.prev_time = 0.0

    def filter(self, raw_lms):
        now = time.time()
        pts = [[float(lm.x), float(lm.y), float(lm.z)] if hasattr(lm, "x") else [float(lm[0]), float(lm[1]), float(lm[2])] for lm in raw_lms]
        if self.prev_lms is None or (now - self.prev_time) > 0.4:
            self.prev_lms = pts
            self.prev_time = now
            return pts

        dx = pts[9][0] - self.prev_lms[9][0]
        dy = pts[9][1] - self.prev_lms[9][1]
        vel = math.hypot(dx, dy)

        base_alpha = float(np.clip(0.50 + vel * 18.0, 0.50, 0.96))
        smoothed = []
        for i in range(21):
            px, py, pz = self.prev_lms[i]
            cx, cy, cz = pts[i]
            pt_vel = math.hypot(cx - px, cy - py)
            a = float(np.clip(base_alpha + pt_vel * 8.0, 0.50, 0.97))
            sx = a * cx + (1.0 - a) * px
            sy = a * cy + (1.0 - a) * py
            sz = a * cz + (1.0 - a) * pz
            smoothed.append([round(sx, 4), round(sy, 4), round(sz, 4)])

        self.prev_lms = smoothed
        self.prev_time = now
        return smoothed

# ── Dynamic Motion / Air-Swipe Detector ────────────────────────────────────
class MotionTracker:
    """
    Tracks palm center trajectory over a short time window to detect crisp
    dynamic Air-Swipes (Left, Right, Up, Down) with cooldown protection.
    """
    def __init__(self, window_sec: float = 0.28, min_displacement: float = 0.24, cooldown: float = 0.85):
        self.history = deque(maxlen=12)
        self.window_sec = window_sec
        self.min_displacement = min_displacement
        self.cooldown = cooldown
        self.last_swipe = 0.0

    def update(self, x: float, y: float, now: float = None):
        t = now if now is not None else time.time()
        self.history.append((t, x, y))
        # Prune stale points
        while self.history and (t - self.history[0][0]) > self.window_sec:
            self.history.popleft()

        if len(self.history) < 3 or (t - self.last_swipe) < self.cooldown:
            return None

        t0, x0, y0 = self.history[0]
        dt = t - t0
        if dt < 0.05:
            return None

        # In mirrored camera coordinates, moving physical hand right decreases raw x
        dx = x - x0
        dy = y - y0
        dist = math.hypot(dx, dy)
        if dist < self.min_displacement:
            return None

        self.last_swipe = t
        self.history.clear()

        if abs(dx) >= abs(dy) * 1.25:
            # Raw x decreasing -> hand moved right on mirrored display
            return "swipe_right" if dx < 0 else "swipe_left"
        elif abs(dy) >= abs(dx) * 1.25:
            return "swipe_up" if dy < 0 else "swipe_down"
        return None

# ── Mathematical Gesture Analysis (18 Single-Hand + 6 Two-Hand + 4 Swipes) ─
def finger_states_from_pts(pts, hand_type: str):
    """
    Rotation-tolerant finger state detector [Thumb, Index, Middle, Ring, Pinky].
    Combines wrist-radial extension with vertical joint checks so tilted hands
    still cleanly classify Open Palm vs Fist!
    """
    th, ip, wrist, mcp2 = pts[4], pts[3], pts[0], pts[2]
    td = math.hypot(th[0] - wrist[0], th[1] - wrist[1])
    md = math.hypot(mcp2[0] - wrist[0], mcp2[1] - wrist[1])
    d_th_mcp5 = math.hypot(th[0] - pts[5][0], th[1] - pts[5][1])
    d_th_mcp17 = math.hypot(th[0] - pts[17][0], th[1] - pts[17][1])
    d_ip_mcp17 = math.hypot(ip[0] - pts[17][0], ip[1] - pts[17][1])
    sz = math.hypot(wrist[0] - pts[9][0], wrist[1] - pts[9][1]) + 1e-5

    if hand_type == "Right":
        thumb = 1 if ((th[0] < ip[0] or d_th_mcp5 / sz > 0.52) and td > md * 1.06 and d_th_mcp17 > d_ip_mcp17 * 0.98) else 0
    else:
        thumb = 1 if ((th[0] > ip[0] or d_th_mcp5 / sz > 0.52) and td > md * 1.06 and d_th_mcp17 > d_ip_mcp17 * 0.98) else 0

    out = [thumb]
    for t, p, m in [(8, 6, 5), (12, 10, 9), (16, 14, 13), (20, 18, 17)]:
        d_tip_w = math.hypot(pts[t][0] - wrist[0], pts[t][1] - wrist[1])
        d_pip_w = math.hypot(pts[p][0] - wrist[0], pts[p][1] - wrist[1])
        d_mcp_w = math.hypot(pts[m][0] - wrist[0], pts[m][1] - wrist[1])
        is_extended = (pts[t][1] < pts[p][1] and d_tip_w > d_pip_w * 1.04) or (d_tip_w > d_pip_w * 1.15 and d_tip_w > d_mcp_w * 1.25)
        out.append(1 if is_extended else 0)
    return out

def hand_size_pts(pts) -> float:
    w, m = pts[0], pts[9]
    return math.hypot(w[0] - m[0], w[1] - m[1]) + 1e-5

def nd_pts(a, b, sz: float) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1]) / sz

def recognize(pts, hand_type: str, buf: deque):
    sz = hand_size_pts(pts)
    fi = finger_states_from_pts(pts, hand_type)
    s = sum(fi)
    th, idx, mid, ring, pinky = pts[4], pts[8], pts[12], pts[16], pts[20]

    d_ti = nd_pts(th, idx, sz)
    d_tm = nd_pts(th, mid, sz)
    d_tr = nd_pts(th, ring, sz)

    if fi == [1, 0, 0, 0, 1]:
        raw = "Shaka 🤙"
    elif fi == [1, 1, 0, 0, 1]:
        raw = "Örümcek Ağı 🕷️"
    elif fi == [0, 1, 0, 0, 1]:
        raw = "Rock 🤘"
    elif fi == [0, 0, 0, 0, 1]:
        raw = "Ağır Çekim ⏱️"
    elif d_ti < 0.24 and fi[2] == 1 and fi[3] == 1 and fi[4] == 1:
        raw = "OK Portal 👌"
    elif d_ti < 0.21 and fi[2] == 0 and fi[3] == 0 and fi[4] == 0:
        raw = "Sol Tık 🤏"
    elif d_tm < 0.21 and fi[1] == 1 and fi[3] == 0 and fi[4] == 0:
        raw = "Sağ Tık 🤏"
    elif d_ti < 0.28 and s <= 2:
        raw = "Pinch → Ses 🔊"
    elif s == 0:
        raw = "Yumruk ✊"
    elif s == 5:
        raw = "Açık El ✋"
    elif fi == [0, 1, 1, 1, 1]:
        raw = "Kalkan 🛡️"
    elif fi == [1, 0, 0, 0, 0]:
        raw = "Thumbs Up 👍" if pts[4][1] < pts[2][1] else "Kara Delik 👎"
    elif fi == [1, 1, 0, 0, 0] and d_ti > 0.42:
        raw = "Lazer Silah 🔫"
    elif fi == [0, 1, 0, 0, 0]:
        raw = "İşaret ☝️"
    elif fi == [0, 1, 1, 0, 0] or fi == [1, 1, 1, 0, 0]:
        raw = "Zafer → Çiz ✌️"
    elif fi == [0, 1, 1, 1, 0] or fi == [1, 1, 1, 1, 0]:
        raw = "Üç Parmak 🤟"
    elif d_tr < 0.24 and fi[1] == 1 and fi[4] == 1:
        raw = "Spock 🖖"
    else:
        raw = "Açık El ✋" if s >= 4 else "—"

    buf.append(raw)
    if len(buf) >= 2:
        top, cnt = Counter(buf).most_common(1)[0]
        if cnt >= 2:
            return top, fi, d_ti, s
    return raw, fi, d_ti, s

def two_hand_event(pts_map, fi_map, state):
    now = time.time()
    rl = pts_map.get("Right")
    ll = pts_map.get("Left")
    if not rl or not ll:
        state.prev_dist = 9999.0
        return None, None

    dist = math.hypot(rl[9][0] - ll[9][0], rl[9][1] - ll[9][1])
    idx_dist = math.hypot(rl[8][0] - ll[8][0], rl[8][1] - ll[8][1])
    th_dist = math.hypot(rl[4][0] - ll[4][0], rl[4][1] - ll[4][1])

    rf = fi_map.get("Right", [0] * 5)
    lf = fi_map.get("Left", [0] * 5)
    rs = sum(rf)
    ls = sum(lf)

    combo_continuous = None
    if rs >= 4 and ls >= 4 and 0.16 < dist < 0.54:
        mx = (rl[9][0] + ll[9][0]) * 0.5
        my = (rl[9][1] + ll[9][1]) * 0.5
        combo_continuous = {
            "type": "energy_sphere",
            "x": round(mx, 4),
            "y": round(my, 4),
            "radius": round(dist, 4)
        }

    evt = None
    if now - state.last_event >= 0.80:
        if idx_dist < 0.14 and th_dist < 0.14:
            evt = "heart_combo"
        elif state.prev_dist > 0.34 and dist < 0.17:
            evt = "clap"
        elif rs == 0 and ls == 0 and dist < 0.35:
            evt = "scene_prev"
        elif rf == [1, 0, 0, 0, 1] and lf == [1, 0, 0, 0, 1]:
            evt = "theme_change"

    if evt:
        state.last_event = now
    state.prev_dist = dist
    return evt, combo_continuous

def calc_zoom(hands_out):
    if len(hands_out) == 2:
        a = hands_out[0]["landmarks"][8]
        b = hands_out[1]["landmarks"][8]
        return round(math.hypot(a[0] - b[0], a[1] - b[1]), 3)
    return None

class ConnState:
    def __init__(self):
        self.prev_dist = 9999.0
        self.last_event = 0.0
        self.bufs = {}
        self.stabilizers = {
            "Right": LandmarkStabilizer(),
            "Left": LandmarkStabilizer()
        }
        self.motion = {
            "Right": MotionTracker(),
            "Left": MotionTracker()
        }

    def buf(self, t: str) -> deque:
        if t not in self.bufs:
            self.bufs[t] = deque(maxlen=4)
        return self.bufs[t]

def process_bgr_frame(frame: np.ndarray, state: ConnState, include_preview: bool = False):
    h_orig, w_orig = frame.shape[:2]
    # Preserve exact incoming aspect ratio (never squash 16:9 or 9:16 mobile frames!)
    max_dim = max(h_orig, w_orig)
    if max_dim > 360:
        scale = 360.0 / max_dim
        small = cv2.resize(frame, (max(64, int(w_orig * scale)), max(64, int(h_orig * scale))), interpolation=cv2.INTER_LINEAR)
    else:
        small = frame
    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
    with HANDS_LOCK:
        res = HANDS.process(rgb)

    hands_out = []
    pts_map = {}
    fi_map = {}
    vol_set = None
    swipe_evt = None
    os_feedback = ""

    if res.multi_hand_landmarks and res.multi_handedness:
        for lo, hness in zip(res.multi_hand_landmarks, res.multi_handedness):
            ht = hness.classification[0].label
            conf = round(float(hness.classification[0].score), 2)
            stab = state.stabilizers.get(ht) or LandmarkStabilizer()
            pts = stab.filter(lo.landmark)

            gesture, fi, d_pi, s = recognize(pts, ht, state.buf(ht))
            pts_map[ht] = pts
            fi_map[ht] = fi

            # Dynamic Air-Swipe check (only when palm is open/moving intentionally)
            if s >= 3 and not swipe_evt:
                sw = state.motion[ht].update(pts[9][0], pts[9][1])
                if sw:
                    swipe_evt = sw
                    os_feedback = execute_swipe_os_action(sw)

            if "Ses" in gesture and OS_CONTROL_SETTINGS["volume_enabled"]:
                vol = np.interp(d_pi, [0.03, 0.28], [0, 100])
                set_vol(vol)
                vol_set = float(vol)
            elif "İşaret" in gesture:
                move_mouse(pts[8][0], pts[8][1])
            elif "Sol Tık" in gesture:
                move_mouse(pts[8][0], pts[8][1])
                trigger_click(False)
            elif "Sağ Tık" in gesture:
                move_mouse(pts[8][0], pts[8][1])
                trigger_click(True)
            elif "Üç Parmak" in gesture:
                trigger_scroll(pts[8][1])

            if not os_feedback:
                macro_msg = execute_custom_macro(gesture)
                if macro_msg:
                    os_feedback = f"⚡ Makro: {macro_msg}"

            hands_out.append({
                "type": ht,
                "confidence": conf,
                "gesture": gesture,
                "fingers": fi,
                "pinch": round(d_pi, 3),
                "finger_sum": s,
                "landmarks": pts
            })

    evt, combo = two_hand_event(pts_map, fi_map, state)
    out = {
        "hands": hands_out,
        "hand_count": len(hands_out),
        "volume": vol_set if vol_set is not None else get_vol(),
        "event": evt,
        "swipe": swipe_evt,
        "combo": combo,
        "os_feedback": os_feedback,
        "zoom": calc_zoom(hands_out),
        "frame_aspect": round(w_orig / max(1, h_orig), 4)
    }
    if include_preview:
        ret, buf = cv2.imencode(".jpg", small, [int(cv2.IMWRITE_JPEG_QUALITY), 65])
        if ret:
            out["preview"] = "data:image/jpeg;base64," + base64.b64encode(buf).decode("utf-8")
    return out

def process_jpeg_bytes(jpg_bytes: bytes, state: ConnState):
    arr = np.frombuffer(jpg_bytes, np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        return None
    return process_bgr_frame(frame, state, include_preview=False)

def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def get_tunnel_url() -> str:
    tunnel_file = os.path.join(BASE_DIR, ".tunnel_url.txt")
    if os.path.exists(tunnel_file):
        try:
            with open(tunnel_file, "r", encoding="utf-8") as f:
                return f.read().strip()
        except Exception:
            pass
    return ""

# ── HTML FRONTEND (v7.0 HoloFlux & Air-Synth Edition) ──────────────────────
HTML = r"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<title>HoloFlux Gesture Engine v7.1 — 3D Holograms & Air-Synth</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
<style>
:root {
  --bg: #04060d;
  --panel: rgba(10, 14, 25, 0.90);
  --border: rgba(255, 255, 255, 0.09);
  --pri: 0, 242, 254;
  --sec: 168, 85, 247;
  --glow: 0 0 22px rgba(var(--pri), 0.35);
  --emerald: #00f2a1;
  --amber: #ffb800;
  --crimson: #ff3b6b;
}
* { margin: 0; padding: 0; box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
html, body {
  width: 100%; height: 100dvh; overflow: hidden;
  background: var(--bg); color: #f8fafc;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  user-select: none;
}

#appRoot {
  width: 100%; height: 100dvh;
  display: flex; flex-direction: column;
  position: relative;
}

/* Top Navbar */
.topbar {
  height: 52px; flex-shrink: 0;
  background: rgba(7, 10, 19, 0.96);
  backdrop-filter: blur(18px);
  border-bottom: 1px solid rgba(var(--pri), 0.28);
  box-shadow: 0 4px 28px rgba(0, 0, 0, 0.55);
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 14px; z-index: 50; gap: 10px;
}
.brand { display: flex; align-items: center; gap: 9px; flex-shrink: 0; }
.brand-dot {
  width: 10px; height: 10px; border-radius: 50%;
  background: rgb(var(--pri));
  box-shadow: 0 0 14px rgb(var(--pri));
}
.brand-title {
  font-size: 0.92rem; font-weight: 800; letter-spacing: 0.5px;
  background: linear-gradient(90deg, rgb(var(--pri)), rgb(var(--sec)));
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.brand-ver {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.64rem; padding: 2px 7px; border-radius: 6px;
  background: rgba(var(--pri), 0.14); color: rgb(var(--pri));
  border: 1px solid rgba(var(--pri), 0.4);
}
.top-actions { display: flex; align-items: center; gap: 5px; flex-wrap: nowrap; overflow-x: auto; }
.top-actions::-webkit-scrollbar { display: none; }
.pill-btn {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 5px 10px; border-radius: 9px;
  font-size: 0.72rem; font-weight: 600; color: #e2e8f0;
  background: rgba(255,255,255,0.06);
  border: 1px solid rgba(255,255,255,0.1);
  cursor: pointer; transition: all 0.16s; white-space: nowrap;
}
.pill-btn:hover {
  background: rgba(var(--pri), 0.14);
  border-color: rgba(var(--pri), 0.55);
  box-shadow: var(--glow);
}
.pill-btn.active {
  background: rgba(var(--pri), 0.22);
  border-color: rgb(var(--pri));
  color: rgb(var(--pri));
  box-shadow: var(--glow);
}
.ws-badge {
  display: flex; align-items: center; gap: 6px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.67rem; color: #cbd5e1;
  padding: 5px 9px; border-radius: 8px;
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.08);
  flex-shrink: 0;
}
.ws-dot {
  width: 7px; height: 7px; border-radius: 50%;
  background: var(--crimson); box-shadow: 0 0 6px var(--crimson);
}
.ws-dot.ok { background: var(--emerald); box-shadow: 0 0 8px var(--emerald); }

/* Workspace */
#workspace {
  flex: 1; display: flex; flex-direction: column;
  overflow: hidden; position: relative;
}

/* Camera Zone */
#camZone {
  position: relative; flex: 0 0 34%;
  background: #050811;
  border-bottom: 1px solid rgba(var(--pri), 0.22);
  overflow: hidden; transition: all 0.25s ease;
}
#workspace.pip-mode #camZone {
  position: absolute; top: 12px; right: 12px;
  width: 140px; height: 186px; z-index: 35;
  border-radius: 14px; border: 1.5px solid rgb(var(--pri));
  box-shadow: 0 12px 32px rgba(0,0,0,0.75), var(--glow);
}

/* Scene Zone */
#sceneZone {
  position: relative; flex: 1;
  background: #03050a; overflow: hidden;
}
#themeBgLayer {
  position: absolute; inset: 0; width: 100%; height: 100%;
  background-size: cover; background-position: center;
  opacity: 0.30; pointer-events: none; transition: background-image 0.5s ease, opacity 0.4s ease;
  filter: saturate(1.35) contrast(1.1);
}
#themeVignette {
  position: absolute; inset: 0; pointer-events: none; z-index: 2;
  background: radial-gradient(circle at center, transparent 42%, rgba(2, 4, 12, 0.85) 100%);
  box-shadow: inset 0 0 70px rgba(var(--pri), 0.2);
}
#frostOverlay {
  position: absolute; inset: 0; pointer-events: none; z-index: 11;
  opacity: 0; transition: opacity 0.3s ease;
  background: radial-gradient(circle at center, rgba(125,211,252,0.03) 45%, rgba(56,189,248,0.22) 100%);
  box-shadow: inset 0 0 85px rgba(125,211,252,0.45);
  border: 2px solid rgba(125,211,252,0.5);
}
#frostOverlay.active { opacity: 1; }

#video, #serverPreview {
  position: absolute; inset: 0; width: 100%; height: 100%;
  object-fit: cover; transform: scaleX(-1);
}
#serverPreview { display: none; }
#handCanvas {
  position: absolute; inset: 0; width: 100%; height: 100%;
  z-index: 4; touch-action: none;
}
#sceneCanvas, #drawCanvas {
  position: absolute; inset: 0; width: 100%; height: 100%;
}
#sceneCanvas { z-index: 1; }
#drawCanvas { z-index: 3; pointer-events: none; }

/* Camera HUD */
.cam-hud-top {
  position: absolute; top: 8px; left: 10px; right: 10px; z-index: 10;
  display: flex; justify-content: space-between; align-items: center;
  pointer-events: none;
}
.cam-tag {
  pointer-events: auto;
  font-size: 0.62rem; font-weight: 700; letter-spacing: 0.8px;
  padding: 4px 10px; border-radius: 20px;
  background: rgba(0,0,0,0.7); border: 1px solid rgba(var(--pri), 0.38);
  color: rgb(var(--pri));
  backdrop-filter: blur(8px); display: inline-flex; align-items: center; gap: 6px;
}
.cam-controls { pointer-events: auto; display: flex; gap: 5px; }
.icon-btn {
  padding: 4px 8px; border-radius: 7px;
  background: rgba(0,0,0,0.7); border: 1px solid rgba(255,255,255,0.16);
  color: #fff; font-size: 0.68rem; font-weight: 600; cursor: pointer;
  backdrop-filter: blur(8px); transition: all 0.15s;
}
.icon-btn:hover { border-color: rgb(var(--pri)); color: rgb(var(--pri)); }

/* Simulator Gesture Strip */
#simHelper {
  position: absolute; bottom: 7px; left: 8px; right: 8px; z-index: 10;
  background: rgba(8, 12, 24, 0.9); border: 1px solid rgba(var(--pri), 0.42);
  border-radius: 9px; padding: 4px 7px;
  display: none; align-items: center; gap: 5px;
  backdrop-filter: blur(8px);
}
.sim-gest-bar {
  display: flex; gap: 4px; overflow-x: auto; max-width: 100%; padding-bottom: 2px;
}
.sim-gest-bar::-webkit-scrollbar { height: 3px; }
.sim-gest-bar::-webkit-scrollbar-thumb { background: rgba(var(--pri), 0.45); border-radius: 3px; }
.sim-g-btn {
  padding: 3px 7px; border-radius: 6px; font-size: 0.65rem;
  background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.1);
  color: #e2e8f0; cursor: pointer; white-space: nowrap;
}
.sim-g-btn.active { background: rgba(var(--pri), 0.28); border-color: rgb(var(--pri)); color: #fff; }

/* Scene Top Bar & Sub-Controls (Holo-Morph Shapes / Air Synth Mode) */
.scene-top-bar {
  position: absolute; top: 10px; left: 12px; right: 12px; z-index: 12;
  display: flex; flex-direction: column; gap: 6px;
  pointer-events: none;
}
.bar-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
.scene-selector, .theme-selector, .sub-toolbar {
  pointer-events: auto;
  display: flex; gap: 4px; overflow-x: auto; max-width: 100%;
  background: rgba(6, 9, 18, 0.84); padding: 4px; border-radius: 11px;
  border: 1px solid rgba(var(--pri), 0.28); backdrop-filter: blur(12px);
}
.scene-selector::-webkit-scrollbar, .theme-selector::-webkit-scrollbar, .sub-toolbar::-webkit-scrollbar { display: none; }
.sc-btn, .th-btn, .sub-btn {
  padding: 5px 9px; border-radius: 7px; border: none;
  background: transparent; color: #94a3b8;
  font-size: 0.71rem; font-weight: 600; cursor: pointer; white-space: nowrap;
  transition: all 0.16s; display: inline-flex; align-items: center; gap: 5px;
}
.sc-btn.active, .th-btn.active, .sub-btn.active {
  background: rgba(var(--pri), 0.24);
  color: #fff; box-shadow: inset 0 0 0 1px rgba(var(--pri), 0.58), var(--glow);
}
.th-swatch { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }

/* Contextual Scene Toolbars */
#holoToolbar, #synthToolbar { display: none; }

/* Status Badges & Center Toast */
.status-badges {
  position: absolute; top: 132px; left: 12px; z-index: 12;
  display: flex; gap: 6px; flex-wrap: wrap; pointer-events: none;
}
.mode-badge {
  font-size: 0.67rem; font-weight: 700; padding: 4px 11px; border-radius: 20px;
  backdrop-filter: blur(8px); display: none;
}
#drawBadge { background: rgba(255, 200, 0, 0.2); border: 1px solid #ffd000; color: #ffd000; }
#frozenBadge {
  background: rgba(56, 189, 248, 0.25); border: 1.5px solid #7dd3fc; color: #e0f2fe;
  pointer-events: auto; cursor: pointer; box-shadow: 0 0 18px rgba(56,189,248,0.45);
}
#frozenBadge:hover { background: rgba(56, 189, 248, 0.42); }
#slowMoBadge { background: rgba(192, 132, 252, 0.22); border: 1px solid #c084fc; color: #e9d5ff; }
.lock-pill {
  font-family: 'JetBrains Mono', monospace; font-size: 0.6rem; font-weight: 700;
  padding: 3px 8px; border-radius: 12px;
  background: rgba(0,0,0,0.68); border: 1px solid rgba(255,255,255,0.14); color: #94a3b8;
}
.lock-pill.locked {
  border-color: var(--emerald); color: var(--emerald);
  box-shadow: 0 0 10px rgba(0,242,161,0.32);
}

#comboToast {
  position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%) scale(0.8);
  z-index: 25; pointer-events: none; opacity: 0;
  font-size: 1.45rem; font-weight: 800; letter-spacing: 0.8px;
  padding: 10px 22px; border-radius: 18px;
  background: rgba(8, 12, 24, 0.86);
  border: 1.5px solid rgb(var(--pri));
  color: #fff; text-shadow: 0 0 16px rgb(var(--pri));
  box-shadow: 0 0 38px rgba(var(--pri), 0.5);
  transition: all 0.22s cubic-bezier(0.18, 0.89, 0.32, 1.28);
}
#comboToast.show { opacity: 1; transform: translate(-50%, -50%) scale(1); }

/* Bottom Dock */
.scene-bottom-dock {
  position: absolute; bottom: 0; left: 0; right: 0; z-index: 12;
  padding: 10px 14px max(env(safe-area-inset-bottom), 10px);
  background: linear-gradient(transparent, rgba(3, 5, 13, 0.95) 48%);
  display: flex; flex-direction: column; gap: 7px;
}
.dock-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
.chips { display: flex; gap: 6px; flex-wrap: wrap; }
.chip {
  padding: 4px 12px; border-radius: 16px; font-size: 0.73rem; font-weight: 700;
  border: 1px solid; white-space: nowrap;
}
.chip.r {
  background: rgba(var(--pri), 0.15); border-color: rgba(var(--pri), 0.55);
  color: rgb(var(--pri)); box-shadow: 0 0 12px rgba(var(--pri), 0.25);
}
.chip.l {
  background: rgba(var(--sec), 0.15); border-color: rgba(var(--sec), 0.55);
  color: rgb(var(--sec)); box-shadow: 0 0 12px rgba(var(--sec), 0.25);
}
.chip.empty { background: rgba(255,255,255,0.04); border-color: rgba(255,255,255,0.09); color: #64748b; }
.tool-group { display: flex; gap: 5px; align-items: center; }

/* Telemetry Sidebar */
#telemetrySidebar {
  background: var(--panel);
  border-left: 1px solid rgba(var(--pri), 0.2);
  display: none; flex-direction: column; gap: 9px;
  padding: 11px; overflow-y: auto; z-index: 25;
}
#telemetrySidebar::-webkit-scrollbar { width: 4px; }
#telemetrySidebar::-webkit-scrollbar-thumb { background: rgba(var(--pri), 0.3); border-radius: 4px; }
.t-card {
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 11px; padding: 9px 10px;
}
.t-title {
  font-size: 0.64rem; font-weight: 700; text-transform: uppercase;
  letter-spacing: 0.9px; color: #94a3b8; margin-bottom: 6px;
  display: flex; justify-content: space-between; align-items: center;
}
.stat-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
.stat-item {
  background: rgba(0,0,0,0.34); padding: 6px 8px; border-radius: 8px;
  border: 1px solid rgba(255,255,255,0.05);
}
.stat-lbl { font-size: 0.58rem; color: #94a3b8; }
.stat-val {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.88rem; font-weight: 700; color: rgb(var(--pri)); margin-top: 1px;
}
#sparkCanvas {
  width: 100%; height: 34px; margin-top: 6px;
  background: rgba(0,0,0,0.28); border-radius: 7px;
  border: 1px solid rgba(255,255,255,0.04); display: block;
}

/* 5-Finger Matrix */
.finger-matrix { display: flex; flex-direction: column; gap: 5px; }
.hand-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.hand-lbl { font-size: 0.66rem; font-weight: 700; color: #cbd5e1; width: 52px; }
.f-bars { display: flex; gap: 4px; flex: 1; }
.f-pill {
  flex: 1; text-align: center; padding: 3px 0; border-radius: 6px;
  font-size: 0.58rem; font-weight: 700;
  background: rgba(255,255,255,0.05); color: #475569;
  border: 1px solid rgba(255,255,255,0.06); transition: all 0.12s;
}
.f-pill.on-r { background: rgba(var(--pri), 0.25); color: rgb(var(--pri)); border-color: rgb(var(--pri)); }
.f-pill.on-l { background: rgba(var(--sec), 0.25); color: rgb(var(--sec)); border-color: rgb(var(--sec)); }

/* OS Switches & Macros */
.switch-row {
  display: flex; justify-content: space-between; align-items: center;
  padding: 4px 0; border-bottom: 1px solid rgba(255,255,255,0.05);
  font-size: 0.70rem; color: #e2e8f0;
}
.switch-row:last-child { border-bottom: none; }
.toggle-btn {
  padding: 3px 8px; border-radius: 6px; font-size: 0.62rem; font-weight: 700;
  border: 1px solid rgba(255,255,255,0.15); background: rgba(255,255,255,0.06);
  color: #94a3b8; cursor: pointer;
}
.toggle-btn.on { background: rgba(0, 242, 161, 0.2); border-color: var(--emerald); color: var(--emerald); }
.vol-wrap { display: flex; align-items: center; gap: 8px; margin-top: 6px; }
.vol-slider { flex: 1; accent-color: rgb(var(--pri)); height: 5px; cursor: pointer; }

/* Event Log */
.event-log {
  font-family: 'JetBrains Mono', monospace; font-size: 0.63rem;
  color: #94a3b8; display: flex; flex-direction: column; gap: 3px;
  max-height: 76px; overflow-y: auto;
}
.event-log div { padding: 2px 5px; background: rgba(0,0,0,0.25); border-radius: 4px; border-left: 2px solid rgb(var(--pri)); }

/* Cheat Grid */
.cheat-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: 5px;
  max-height: 210px; overflow-y: auto; padding-right: 2px;
}
.cheat-grid::-webkit-scrollbar { width: 4px; }
.cheat-grid::-webkit-scrollbar-thumb { background: rgba(var(--pri), 0.35); border-radius: 4px; }
.cheat-item {
  padding: 5px 7px; border-radius: 7px;
  background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.06);
  font-size: 0.62rem; color: #94a3b8; cursor: pointer; transition: all 0.14s;
}
.cheat-item:hover {
  border-color: rgb(var(--pri)); background: rgba(var(--pri), 0.12); color: #fff;
}
.cheat-item b { color: #f8fafc; display: block; font-size: 0.67rem; margin-bottom: 1px; }

/* Desktop Widescreen Layout */
@media (min-width: 960px) {
  #workspace { flex-direction: row; }
  #sceneZone { flex: 1; order: 1; }
  #rightColumn {
    width: 408px; flex-shrink: 0; order: 2;
    display: flex; flex-direction: column;
    border-left: 1px solid rgba(var(--pri), 0.24);
    background: var(--panel);
  }
  #camZone {
    flex: 0 0 245px; width: 100%;
    border-bottom: 1px solid rgba(var(--pri), 0.22);
  }
  #telemetrySidebar { display: flex; flex: 1; border-left: none; }
  .mobile-only { display: none !important; }
}

@media (max-width: 959px) {
  .desktop-only-txt { display: none; }
  .topbar { padding: 0 8px; gap: 6px; }
  .brand-title { font-size: 0.78rem; letter-spacing: 0.2px; }
  .brand-ver { display: none; }
  .pill-btn { padding: 5px 8px; font-size: 0.68rem; }
  .ws-badge { display: none; }
  #rightColumn { display: contents; }
  #telemetrySidebar.mobile-open {
    display: flex; position: fixed; inset: 52px 0 0 0;
    background: rgba(8, 11, 20, 0.98); z-index: 120;
  }
}

.flash { position: absolute; inset: 0; z-index: 20; pointer-events: none; opacity: 0; transition: opacity 0.09s; }
.modal-backdrop {
  position: fixed; inset: 0; z-index: 250;
  background: rgba(2, 4, 10, 0.85); backdrop-filter: blur(10px);
  display: none; align-items: center; justify-content: center; padding: 20px;
}
.modal-card {
  width: 100%; max-width: 450px;
  background: #0d1222; border: 1px solid rgba(var(--pri), 0.38);
  border-radius: 18px; padding: 22px; text-align: center;
  box-shadow: 0 25px 60px rgba(0,0,0,0.75), var(--glow);
}
.qr-box { background: #fff; padding: 12px; border-radius: 12px; display: inline-block; margin: 12px auto; }
.url-box {
  font-family: 'JetBrains Mono', monospace; font-size: 0.74rem;
  background: rgba(255,255,255,0.06); padding: 8px 10px; border-radius: 8px;
  color: rgb(var(--pri)); word-break: break-all; margin: 6px 0;
}
.macro-row {
  display: flex; justify-content: space-between; align-items: center; gap: 10px;
  padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,0.07); text-align: left;
  font-size: 0.78rem;
}
.macro-select {
  background: #172038; color: #fff; border: 1px solid rgba(var(--pri), 0.4);
  border-radius: 7px; padding: 5px 8px; font-size: 0.74rem;
}

@keyframes heartFloat {
  0% { opacity: 1; transform: translateY(0) scale(1); }
  100% { opacity: 0; transform: translateY(-145px) scale(1.75); }
}
@keyframes shake {
  0%,100% { transform: translate(0); }
  25% { transform: translate(-9px, 5px); }
  50% { transform: translate(9px, -5px); }
  75% { transform: translate(-6px, 6px); }
}
</style>
</head>
<body>

<div id="appRoot">
  <!-- TOPBAR -->
  <header class="topbar">
    <div class="brand">
      <div class="brand-dot"></div>
      <span class="brand-title">HOLOFLUX<span class="desktop-only-txt"> GESTURE ENGINE</span></span>
      <span class="brand-ver">v7.1 PRO</span>
    </div>
    <div class="top-actions">
      <button class="pill-btn" id="btnModeWeb" onclick="switchInputMode('webrtc')">📷 <span data-i18n="cam">Kamera</span></button>
      <button class="pill-btn" id="btnModePC" onclick="switchInputMode('server')">💻 PC Cam</button>
      <button class="pill-btn" id="btnModeSim" onclick="switchInputMode('sim')">🤖 <span data-i18n="sim">Sanal El</span></button>
      <button class="pill-btn active" id="btnAudioToggle" onclick="toggleAudioEngine()">🔊 SFX</button>
      <button class="pill-btn" id="btnAmbientToggle" onclick="toggleAmbientDrone()">🎵 Drone</button>
      <button class="pill-btn" onclick="openMacroModal()">⚡ <span data-i18n="macros">Makrolar</span></button>
      <button class="pill-btn" onclick="openConnectModal()">📱 QR</button>
      <button class="pill-btn" id="btnLang" onclick="toggleLang()">🇬🇧 EN</button>
      <button class="pill-btn mobile-only" onclick="toggleMobileTelemetry()">⚙️ Panel</button>
      <div class="ws-badge">
        <span id="fpsTop">60 FPS</span>
        <span class="ws-dot" id="wsDot"></span>
      </div>
    </div>
  </header>

  <div id="workspace">
    <div id="rightColumn">
      <!-- CAMERA & ZERO-DRIFT SKELETON VIEWPORT -->
      <div id="camZone">
        <video id="video" autoplay playsinline muted></video>
        <img id="serverPreview" alt="PC Camera Stream">
        <canvas id="handCanvas"></canvas>

        <div class="cam-hud-top">
          <div style="display:flex;align-items:center;gap:6px;pointer-events:auto">
            <div class="cam-tag"><span id="camModeLabel">📷 SIFIR-KAYMA İSKELET</span></div>
            <span class="lock-pill" id="handLockTag">🔍 ARANIYOR</span>
          </div>
          <div class="cam-controls">
            <button class="icon-btn" id="btnFlipCam" onclick="flipCamera()">🔄 Çevir</button>
            <button class="icon-btn mobile-only" onclick="togglePiP()">🔲 PiP</button>
          </div>
        </div>

        <div id="simHelper">
          <div class="sim-gest-bar" id="simGestBar"></div>
        </div>
      </div>

      <!-- TELEMETRY & AUTOMATION SIDEBAR -->
      <aside id="telemetrySidebar">
        <div class="t-card">
          <div class="t-title">
            <span data-i18n="telemetry">CANLI TELEMETRİ & ANALİTİK</span>
            <span id="latencyLbl" style="color:var(--emerald)">~18ms</span>
          </div>
          <div class="stat-grid">
            <div class="stat-item">
              <div class="stat-lbl" data-i18n="hands">ELLER</div>
              <div class="stat-val" id="statHands">0</div>
            </div>
            <div class="stat-item">
              <div class="stat-lbl">PINCH</div>
              <div class="stat-val" id="statPinch">—</div>
            </div>
            <div class="stat-item">
              <div class="stat-lbl">ZOOM</div>
              <div class="stat-val" id="statZoom">1.0x</div>
            </div>
          </div>
          <canvas id="sparkCanvas" width="360" height="34"></canvas>
        </div>

        <div class="t-card">
          <div class="t-title"><span data-i18n="fingers">PARMAK MATRİSİ</span><span>21 3D EKLEM</span></div>
          <div class="finger-matrix">
            <div class="hand-row">
              <span class="hand-lbl">✋ SAĞ</span>
              <div class="f-bars" id="fBarsR">
                <div class="f-pill">B</div><div class="f-pill">İ</div><div class="f-pill">O</div><div class="f-pill">Y</div><div class="f-pill">S</div>
              </div>
            </div>
            <div class="hand-row">
              <span class="hand-lbl">🤚 SOL</span>
              <div class="f-bars" id="fBarsL">
                <div class="f-pill">B</div><div class="f-pill">İ</div><div class="f-pill">O</div><div class="f-pill">Y</div><div class="f-pill">S</div>
              </div>
            </div>
          </div>
        </div>

        <div class="t-card">
          <div class="t-title"><span data-i18n="os_ctrl">OS & ÜRETKENLİK KONTROLÜ</span><span>PYAUTOGUI</span></div>
          <div class="switch-row">
            <span>🖱️ <span data-i18n="sw_mouse">İşaret Parmağı Fare & Tık</span></span>
            <button class="toggle-btn" id="btnOsMouse" onclick="toggleOsSetting('mouse_enabled')">OFF</button>
          </div>
          <div class="switch-row">
            <span>🔊 <span data-i18n="sw_vol">Pinch Sistem Sesi</span></span>
            <button class="toggle-btn on" id="btnOsVol" onclick="toggleOsSetting('volume_enabled')">ON</button>
          </div>
          <div class="switch-row">
            <span>📊 <span data-i18n="sw_pres">Sunum Modu (Swipe Slayt)</span></span>
            <button class="toggle-btn" id="btnOsPres" onclick="toggleOsSetting('presentation_mode')">OFF</button>
          </div>
          <div class="switch-row">
            <span>🎵 <span data-i18n="sw_media">Medya Modu (Spotify/YT)</span></span>
            <button class="toggle-btn" id="btnOsMedia" onclick="toggleOsSetting('media_mode')">OFF</button>
          </div>
          <div class="switch-row">
            <span>⚡ <span data-i18n="sw_macro">Özel Kısayol Makroları</span></span>
            <button class="toggle-btn" id="btnOsMacro" onclick="toggleOsSetting('macros_enabled')">OFF</button>
          </div>
          <div class="vol-wrap">
            <span style="font-size:0.68rem;color:#94a3b8;width:58px">Vol: <b id="volTxt" style="color:#fff">50%</b></span>
            <input type="range" min="0" max="100" value="50" class="vol-slider" id="volSlider" oninput="manualVolume(this.value)">
          </div>
        </div>

        <div class="t-card">
          <div class="t-title"><span data-i18n="events">SON TETİKLENEN OLAYLAR</span><span>CANLI LOG</span></div>
          <div class="event-log" id="eventLog">
            <div>[v7.1] HoloFlux & Air-Synth hazır.</div>
          </div>
        </div>

        <div class="t-card" style="flex:1;display:flex;flex-direction:column">
          <div class="t-title">
            <span data-i18n="cheat">JEST REHBERİ (TIKLA & TEST ET)</span>
            <span>28 HAREKET</span>
          </div>
          <div class="cheat-grid" id="cheatGrid"></div>
        </div>
      </aside>
    </div>

    <!-- INTERACTIVE SCENE ZONE -->
    <div id="sceneZone">
      <div id="themeBgLayer"></div>
      <canvas id="sceneCanvas"></canvas>
      <canvas id="drawCanvas"></canvas>
      <div id="themeVignette"></div>
      <div id="frostOverlay"></div>

      <!-- Scene, Theme & Contextual Sub-Toolbars -->
      <div class="scene-top-bar">
        <div class="bar-row">
          <div class="scene-selector" id="sceneSelector"></div>
        </div>
        <div class="bar-row">
          <div class="theme-selector" id="themeSelector"></div>
        </div>
        <div class="bar-row">
          <!-- Contextual 3D Holo-Morph Shape Switcher -->
          <div class="sub-toolbar" id="holoToolbar">
            <button class="sub-btn active" onclick="setHoloShape(0)">🌐 Sphere</button>
            <button class="sub-btn" onclick="setHoloShape(1)">🧬 DNA Helix</button>
            <button class="sub-btn" onclick="setHoloShape(2)">🪐 Saturn Rings</button>
            <button class="sub-btn" onclick="setHoloShape(3)">🍩 Quantum Torus</button>
            <button class="sub-btn" onclick="setHoloShape(4)">💎 Hypercube</button>
          </div>
          <!-- Contextual Air Synth Mode Switcher -->
          <div class="sub-toolbar" id="synthToolbar">
            <button class="sub-btn active" id="btnSynthPiano" onclick="setSynthMode('piano')">🎹 Hologram Piano (8 Tuş)</button>
            <button class="sub-btn" id="btnSynthTheremin" onclick="setSynthMode('theremin')">📡 Virtual Theremin (Hz)</button>
            <span id="synthNoteReadout" style="font-family:'JetBrains Mono',monospace;font-size:0.72rem;color:rgb(var(--pri));padding:4px 10px;font-weight:700">C4 · 261.6 Hz</span>
          </div>
        </div>
      </div>

      <!-- Active Badges -->
      <div class="status-badges">
        <div class="mode-badge" id="drawBadge">✌️ NEON ÇİZİM AKTİF</div>
        <div class="mode-badge" id="frozenBadge" onclick="setFrozen(false)" title="Tıkla veya elini aç">❄️ ZAMAN DONDURULDU · Açmak için tıkla / Elini aç ✋</div>
        <div class="mode-badge" id="slowMoBadge">⏱️ AĞIR ÇEKİM (0.25x)</div>
      </div>

      <!-- Center Combo Toast -->
      <div id="comboToast">⚡ HOLOFLUX!</div>

      <!-- Flash Overlay -->
      <div class="flash" id="flash"></div>

      <!-- Bottom Dock -->
      <div class="scene-bottom-dock">
        <div class="dock-row">
          <div class="chips" id="chips">
            <div class="chip empty">El bekleniyor…</div>
          </div>
          <div class="tool-group">
            <button class="pill-btn" id="btnFreezeToggle" onclick="setFrozen(!S.frozen)">❄️ <span data-i18n="freeze">Dondur</span></button>
            <button class="pill-btn" id="btnManualDraw" onclick="toggleManualDraw()">✏️ <span data-i18n="draw">Çizim</span></button>
            <button class="pill-btn" onclick="clearDrawCanvas()">🗑️ <span data-i18n="clear">Temizle</span></button>
            <button class="pill-btn" onclick="saveSnapshot()">📸 <span data-i18n="snap">PNG</span></button>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- QR CONNECTION MODAL -->
<div class="modal-backdrop" id="connectModal" onclick="if(event.target===this)closeConnectModal()">
  <div class="modal-card">
    <h3 style="font-size:1.08rem;margin-bottom:6px">📱 Telefon veya Tabletten Bağlan</h3>
    <p style="font-size:0.76rem;color:#94a3b8;line-height:1.5">
      Telefon kamerasını kablosuz sensör olarak kullanmak veya sahneyi telefondan yönetmek için QR kodu okutun:
    </p>
    <div class="qr-box"><img id="qrImg" width="170" height="170" alt="QR Code" src=""></div>
    <div id="tunnelBoxWrap" style="display:none">
      <div style="font-size:0.66rem;color:#00f2a1;font-weight:700">🌐 CLOUDFLARE HTTPS (KAMERA İZNİ DESTEKLİ)</div>
      <div class="url-box" id="tunnelUrlTxt"></div>
    </div>
    <div>
      <div style="font-size:0.66rem;color:#94a3b8;font-weight:700">🏠 YEREL AĞ (AYNI WI-FI)</div>
      <div class="url-box" id="lanUrlTxt"></div>
    </div>
    <button class="pill-btn active" style="margin-top:12px;width:100%;justify-content:center;padding:10px" onclick="closeConnectModal()">Kapat</button>
  </div>
</div>

<!-- CUSTOM MACRO EDITOR MODAL -->
<div class="modal-backdrop" id="macroModal" onclick="if(event.target===this)closeMacroModal()">
  <div class="modal-card">
    <h3 style="font-size:1.06rem;margin-bottom:6px">⚡ Özel Jest → Kısayol Makro Yöneticisi</h3>
    <p style="font-size:0.74rem;color:#94a3b8;margin-bottom:12px">
      Sağ panelden "Özel Kısayol Makroları" açıkken el hareketleriniz aşağıdaki bilgisayar kısayollarını otomatik çalıştırır:
    </p>
    <div id="macroList"></div>
    <button class="pill-btn active" style="margin-top:14px;width:100%;justify-content:center;padding:10px" onclick="closeMacroModal()">Kaydet ve Kapat</button>
  </div>
</div>

<canvas id="capCanvas" width="256" height="192" style="display:none"></canvas>

<script>
'use strict';

/* ═══════════ I18N BILINGUAL SUPPORT (TR / EN) ══════════════════ */
const I18N = {
  tr: {
    cam: 'Kamera', sim: 'Sanal El', macros: 'Makrolar',
    telemetry: 'CANLI TELEMETRİ & ANALİTİK', hands: 'ELLER', fingers: 'PARMAK MATRİSİ',
    os_ctrl: 'OS & ÜRETKENLİK KONTROLÜ', sw_mouse: 'İşaret Parmağı Fare & Tık',
    sw_vol: 'Pinch Sistem Sesi', sw_pres: 'Sunum Modu (Swipe Slayt)',
    sw_media: 'Medya Modu (Spotify/YT)', sw_macro: 'Özel Kısayol Makroları',
    events: 'SON TETİKLENEN OLAYLAR', cheat: 'JEST REHBERİ (TIKLA & TEST ET)',
    freeze: 'Dondur', draw: 'Çizim', clear: 'Temizle', snap: 'PNG'
  },
  en: {
    cam: 'Camera', sim: 'Virtual Hand', macros: 'Macros',
    telemetry: 'LIVE TELEMETRY & ANALYTICS', hands: 'HANDS', fingers: 'FINGER MATRIX',
    os_ctrl: 'OS & PRODUCTIVITY CONTROL', sw_mouse: 'Index Pointer & Click',
    sw_vol: 'Pinch System Volume', sw_pres: 'Presentation (Air-Swipe)',
    sw_media: 'Media Control (Spotify/YT)', sw_macro: 'Custom Shortcut Macros',
    events: 'LIVE EVENT FEED', cheat: 'GESTURE GUIDE (CLICK TO TEST)',
    freeze: 'Freeze', draw: 'Draw', clear: 'Clear', snap: 'PNG'
  }
};
let curLang = 'tr';
function toggleLang() {
  curLang = curLang === 'tr' ? 'en' : 'tr';
  document.getElementById('btnLang').textContent = curLang === 'tr' ? '🇬🇧 EN' : '🇹🇷 TR';
  document.querySelectorAll('[data-i18n]').forEach(el => {
    const k = el.getAttribute('data-i18n');
    if (I18N[curLang][k]) el.textContent = I18N[curLang][k];
  });
}

/* ═══════════ POLYPHONIC WEB AUDIO SYNTHESIZER & ANALYSER ══════ */
const SFX = (() => {
  let ctx = null, analyser = null, waveData = null;
  let enabled = true;
  let droneOsc1 = null, droneOsc2 = null, droneGain = null;
  let drawOsc = null, drawGain = null;
  let thereminOsc = null, thereminGain = null, thereminFilter = null;

  function init() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (AC) {
        ctx = new AC();
        analyser = ctx.createAnalyser();
        analyser.fftSize = 128;
        analyser.connect(ctx.destination);
        waveData = new Uint8Array(analyser.frequencyBinCount);
      }
    }
    if (ctx && ctx.state === 'suspended') ctx.resume();
  }

  function dest() { return analyser || (ctx ? ctx.destination : null); }

  function playTone(freq, endFreq, dur, type = 'sine', vol = 0.14) {
    if (!enabled) return;
    init();
    if (!ctx) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, now);
    if (endFreq !== freq) osc.frequency.exponentialRampToValueAtTime(Math.max(20, endFreq), now + dur);
    g.gain.setValueAtTime(vol, now);
    g.gain.exponentialRampToValueAtTime(0.001, now + dur);
    osc.connect(g);
    g.connect(dest());
    osc.start(now);
    osc.stop(now + dur);
  }

  function playPianoNote(freq) {
    if (!enabled) return;
    init();
    if (!ctx) return;
    const now = ctx.currentTime;
    // Layered lush FM-like hologram bell + pad
    [1, 2].forEach((mult, idx) => {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = idx === 0 ? 'triangle' : 'sine';
      osc.frequency.setValueAtTime(freq * mult, now);
      g.gain.setValueAtTime(idx === 0 ? 0.18 : 0.06, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + (idx === 0 ? 0.65 : 0.35));
      osc.connect(g);
      g.connect(dest());
      osc.start(now);
      osc.stop(now + 0.7);
    });
  }

  function setTheremin(active, freq = 440, vol = 0.12) {
    if (!enabled) active = false;
    if (active) {
      init();
      if (!ctx) return;
      if (!thereminOsc) {
        thereminOsc = ctx.createOscillator();
        thereminFilter = ctx.createBiquadFilter();
        thereminGain = ctx.createGain();
        thereminOsc.type = 'sawtooth';
        thereminFilter.type = 'lowpass';
        thereminFilter.frequency.value = 1400;
        thereminGain.gain.value = 0.001;
        thereminOsc.connect(thereminFilter);
        thereminFilter.connect(thereminGain);
        thereminGain.connect(dest());
        thereminOsc.start();
      }
      thereminOsc.frequency.setTargetAtTime(freq, ctx.currentTime, 0.04);
      thereminGain.gain.setTargetAtTime(Math.min(0.18, vol), ctx.currentTime, 0.06);
      thereminFilter.frequency.setTargetAtTime(400 + freq * 2.5, ctx.currentTime, 0.05);
    } else if (thereminGain && ctx) {
      thereminGain.gain.setTargetAtTime(0.0001, ctx.currentTime, 0.06);
    }
  }

  function getSpectrum() {
    if (analyser && waveData) {
      analyser.getByteFrequencyData(waveData);
      return waveData;
    }
    return null;
  }

  function laser() { playTone(980, 140, 0.22, 'sawtooth', 0.12); playTone(1400, 220, 0.18, 'square', 0.06); }
  function spiderWeb() { playTone(320, 1250, 0.16, 'triangle', 0.12); setTimeout(() => playTone(1250, 480, 0.14, 'sine', 0.09), 70); }
  function shockwave() { playTone(150, 32, 0.55, 'sawtooth', 0.22); playTone(90, 24, 0.60, 'triangle', 0.25); }
  function freeze() { [1046.5, 1318.5, 1567.9, 2093.0].forEach((f, i) => setTimeout(() => playTone(f, f * 1.02, 0.35, 'sine', 0.08), i * 55)); }
  function heartChime() { [523.25, 659.25, 783.99, 987.77, 1318.5].forEach((f, i) => setTimeout(() => playTone(f, f, 0.42, 'triangle', 0.09), i * 65)); }
  function portal() { playTone(220, 880, 0.38, 'sine', 0.13); playTone(330, 660, 0.38, 'triangle', 0.09); }
  function shield() { playTone(180, 360, 0.28, 'sine', 0.11); }
  function blackHole() { playTone(420, 48, 0.50, 'sine', 0.18); }
  function swipe() { playTone(280, 660, 0.14, 'sine', 0.09); }

  function setDrawHum(active, speed = 0.5) {
    if (!enabled) active = false;
    if (active) {
      init();
      if (!ctx) return;
      if (!drawOsc) {
        drawOsc = ctx.createOscillator();
        drawGain = ctx.createGain();
        drawOsc.type = 'sine';
        drawOsc.frequency.value = 260;
        drawGain.gain.value = 0.03;
        drawOsc.connect(drawGain);
        drawGain.connect(dest());
        drawOsc.start();
      }
      drawOsc.frequency.setTargetAtTime(240 + speed * 420, ctx.currentTime, 0.05);
    } else if (drawOsc) {
      try { drawOsc.stop(); } catch (e) {}
      drawOsc = null; drawGain = null;
    }
  }

  function toggleDrone(baseFreq = 110) {
    init();
    if (!ctx) return false;
    if (droneOsc1) {
      try { droneOsc1.stop(); droneOsc2.stop(); } catch (e) {}
      droneOsc1 = null; droneOsc2 = null; droneGain = null;
      return false;
    }
    droneOsc1 = ctx.createOscillator();
    droneOsc2 = ctx.createOscillator();
    droneGain = ctx.createGain();
    droneOsc1.type = 'sine';
    droneOsc2.type = 'triangle';
    droneOsc1.frequency.value = baseFreq;
    droneOsc2.frequency.value = baseFreq * 1.5;
    droneGain.gain.value = 0.038;
    droneOsc1.connect(droneGain);
    droneOsc2.connect(droneGain);
    droneGain.connect(dest());
    droneOsc1.start();
    droneOsc2.start();
    return true;
  }

  function setDroneFreq(baseFreq) {
    if (droneOsc1 && ctx) {
      droneOsc1.frequency.setTargetAtTime(baseFreq, ctx.currentTime, 0.2);
      droneOsc2.frequency.setTargetAtTime(baseFreq * 1.5, ctx.currentTime, 0.2);
    }
  }

  return {
    get enabled() { return enabled; },
    set enabled(v) { enabled = v; if (!v) { setDrawHum(false); setTheremin(false); } },
    playPianoNote, setTheremin, getSpectrum,
    laser, spiderWeb, shockwave, freeze, heartChime, portal, shield, blackHole, swipe,
    setDrawHum, toggleDrone, setDroneFreq
  };
})();

/* ═══════════ 8 ULTRA-RICH THEMES (WITH AI TEXTURES) ═══════════ */
const THEMES = [
  { name: '⚡ Cyber Neon',    pri: '0,242,254',   sec: '168,85,247',  bg: 'rgba(3,6,18,{a})',   tex: '/assets/bg_cyber_neon.png',     freq: 110 },
  { name: '🌋 Solar Inferno', pri: '255,105,0',   sec: '255,30,80',   bg: 'rgba(20,4,2,{a})',   tex: '/assets/bg_solar_inferno.png',  freq: 98  },
  { name: '🧬 Quantum Biolab',pri: '0,245,140',   sec: '0,195,255',   bg: 'rgba(1,15,9,{a})',   tex: '/assets/bg_quantum_biolab.png', freq: 130.8},
  { name: '🌆 Synthwave 84',  pri: '255,42,165',  sec: '255,190,0',   bg: 'rgba(18,3,24,{a})',  tex: '/assets/bg_synthwave_84.png',   freq: 123.5},
  { name: '❄️ Arctic Zero',   pri: '130,225,255', sec: '215,248,255', bg: 'rgba(2,9,24,{a})',   tex: '/assets/bg_arctic_zero.png',    freq: 146.8},
  { name: '🩸 Blood Moon',    pri: '255,25,75',   sec: '160,30,220',  bg: 'rgba(18,2,8,{a})',   tex: '/assets/bg_solar_inferno.png',  freq: 87.3 },
  { name: '👑 Hypernova Gold',pri: '255,205,35',  sec: '255,115,0',   bg: 'rgba(18,12,2,{a})',  tex: '/assets/bg_solar_inferno.png',  freq: 164.8},
  { name: '🌌 Void Abyss',    pri: '135,95,255',  sec: '0,210,255',   bg: 'rgba(4,2,18,{a})',   tex: '/assets/bg_cyber_neon.png',     freq: 103.8}
];

/* ═══════════ GLOBAL STATE ══════════════════════════════════════ */
const S = {
  scene: 0,       // Default to 0 = 🧊 3D Holo-Morph!
  theme: 0,
  holoShape: 1,   // 0:Sphere, 1:DNA Helix, 2:Saturn, 3:Torus, 4:Hypercube
  synthMode: 'piano', // 'piano' | 'theremin'
  frozen: false,
  slowMo: false,
  drawMode: false,
  manualDraw: false,
  inputMode: 'webrtc',
  facingMode: 'user',
  zoomScale: 1.0,
  lastEvt: 0,
  simX: 0.5,
  simY: 0.5,
  simGestureIdx: 0,
  fistHoldStart: 0,
  freezeCooldownUntil: 0,
  lastHandSeenTs: 0,
  smoothHands: [],
  handData: { hands: [], hand_count: 0, volume: 50, event: null, swipe: null, combo: null, zoom: null },
  projectiles: [],
  fpsHistory: Array(45).fill(60)
};

function T() { return THEMES[S.theme]; }
function bgColor(a) { return T().bg.replace('{a}', a); }

const GESTURE_PRESETS = [
  { name: 'Açık El ✋',       desc: 'Çekim alanı & 3D Döndür', fingers: [1,1,1,1,1], pinch: 0.45 },
  { name: '⚡ Kamehameha',    desc: '2 El Enerji Küresi',      fingers: [1,1,1,1,1], pinch: 0.45, twoHand: 'energy' },
  { name: 'Lazer Silah 🔫',   desc: 'Plazma ateşi fırlat!',    fingers: [1,1,0,0,0], pinch: 0.48 },
  { name: 'Örümcek Ağı 🕷️',   desc: 'Elektrik ağı fırlat!',    fingers: [1,1,0,0,1], pinch: 0.48 },
  { name: 'Kalkan 🛡️',        desc: 'Altıgen enerji kalkanı',  fingers: [0,1,1,1,1], pinch: 0.42 },
  { name: 'Zafer → Çiz ✌️',   desc: 'Havada neon çizim',       fingers: [0,1,1,0,0], pinch: 0.40 },
  { name: 'Rock 🤘',          desc: 'Şok dalgası & 3D Morph',  fingers: [0,1,0,0,1], pinch: 0.45 },
  { name: 'Yumruk ✊',        desc: 'Zamanı dondur / İçe çek', fingers: [0,0,0,0,0], pinch: 0.30 },
  { name: 'Ağır Çekim ⏱️',    desc: 'Serçe Bullet-Time 0.25x', fingers: [0,0,0,0,1], pinch: 0.45 },
  { name: 'OK Portal 👌',     desc: 'Boyut portalı & Zoom+',   fingers: [0,0,1,1,1], pinch: 0.08 },
  { name: 'Kara Delik 👎',    desc: 'Yerçekimi girdabı 🕳️',    fingers: [1,0,0,0,0], pinch: 0.45, down: true },
  { name: 'Thumbs Up 👍',     desc: 'Kalp yağmuru / Makro',    fingers: [1,0,0,0,0], pinch: 0.45 },
  { name: 'Shaka 🤙',         desc: 'Tema & Atmosfer değiştir',fingers: [1,0,0,0,1], pinch: 0.50 },
  { name: 'Pinch → Ses 🔊',   desc: 'Sistem sesini ayarla',    fingers: [1,1,0,0,0], pinch: 0.12 },
  { name: 'İşaret ☝️',        desc: 'Fare / Air Piano Çal',    fingers: [0,1,0,0,0], pinch: 0.42 },
  { name: 'Spock 🖖',         desc: 'Çizimi temizle',          fingers: [0,1,1,1,1], pinch: 0.20 }
];

/* ═══════════ DOM & CANVAS REFS ═════════════════════════════════ */
const video   = document.getElementById('video');
const srvPrev = document.getElementById('serverPreview');
const handC   = document.getElementById('handCanvas');
const sceneC  = document.getElementById('sceneCanvas');
const drawC   = document.getElementById('drawCanvas');
const capC    = document.getElementById('capCanvas');
const sparkC  = document.getElementById('sparkCanvas');
const handX   = handC.getContext('2d');
const sceneX  = sceneC.getContext('2d');
const drawX   = drawC.getContext('2d');
const capX    = capC.getContext('2d');
const sparkX  = sparkC.getContext('2d');

/* ═══════════ ZERO-DRIFT CAMERA GEOMETRY MAPPER ════════════════ */
function mapCamCoord(normX, normY, cw, ch) {
  const mirrorX = (S.inputMode === 'webrtc' && S.facingMode === 'environment') ? normX : (1.0 - normX);
  let vw = 320, vh = 240;
  if (S.inputMode === 'webrtc' && video.videoWidth > 0 && video.videoHeight > 0) {
    vw = video.videoWidth; vh = video.videoHeight;
  } else if (S.inputMode === 'server' && srvPrev.naturalWidth > 0 && srvPrev.naturalHeight > 0) {
    vw = srvPrev.naturalWidth; vh = srvPrev.naturalHeight;
  } else if (S.inputMode === 'sim') {
    return [mirrorX * cw, normY * ch];
  }
  const scale = Math.max(cw / vw, ch / vh);
  const drawW = vw * scale, drawH = vh * scale;
  const ox = (cw - drawW) * 0.5, oy = (ch - drawH) * 0.5;
  return [ox + mirrorX * drawW, oy + normY * drawH];
}

function interpolateHands60FPS() {
  const target = S.handData.hands || [];
  const now = performance.now();
  if (!target.length) {
    // 140ms grace hold prevents single-frame blink/drop on dark/fast frames
    if (S.smoothHands.length && (now - S.lastHandSeenTs) < 140) {
      return S.smoothHands;
    }
    S.smoothHands = [];
    return [];
  }
  S.lastHandSeenTs = now;
  if (S.smoothHands.length !== target.length) {
    S.smoothHands = JSON.parse(JSON.stringify(target));
    return S.smoothHands;
  }
  const lerp = S.inputMode === 'sim' ? 0.88 : 0.78;
  for (let h = 0; h < target.length; h++) {
    const th = target[h], sh = S.smoothHands[h];
    sh.type = th.type; sh.gesture = th.gesture; sh.fingers = th.fingers; sh.pinch = th.pinch; sh.finger_sum = th.finger_sum;
    for (let i = 0; i < 21; i++) {
      sh.landmarks[i][0] += (th.landmarks[i][0] - sh.landmarks[i][0]) * lerp;
      sh.landmarks[i][1] += (th.landmarks[i][1] - sh.landmarks[i][1]) * lerp;
      sh.landmarks[i][2] += (th.landmarks[i][2] - sh.landmarks[i][2]) * lerp;
    }
  }
  return S.smoothHands;
}

/* ═══════════ 8 INTERACTIVE 60-FPS SCENES ═══════════════════════ */

/* 0 — 🧊 3D HOLO-MORPH PARTICLE UNIVERSE (NEW IN v7.0!) */
const holoMorph = (() => {
  const N = 850;
  let pts = [];
  let rotX = 0.2, rotY = 0;
  let targetRotX = 0.2, targetRotY = 0;
  const SHAPE_NAMES = ['Sphere', 'DNA Helix', 'Saturn Rings', 'Quantum Torus', 'Hypercube'];

  function targetFor(idx, shape) {
    const u = idx / N;
    if (shape === 0) {
      // Fibonacci Sphere
      const phi = Math.acos(1 - 2 * (idx + 0.5) / N);
      const theta = Math.PI * (1 + Math.sqrt(5)) * idx;
      const r = 1.0;
      return [r * Math.sin(phi) * Math.cos(theta), r * Math.cos(phi), r * Math.sin(phi) * Math.sin(theta)];
    } else if (shape === 1) {
      // Double Helix DNA + rungs
      const strand = idx % 3;
      const t = (u - 0.5) * Math.PI * 5.5;
      const y = (u - 0.5) * 2.1;
      if (strand === 0) return [Math.cos(t) * 0.62, y, Math.sin(t) * 0.62];
      if (strand === 1) return [Math.cos(t + Math.PI) * 0.62, y, Math.sin(t + Math.PI) * 0.62];
      const frac = ((idx % 17) / 16) * 2 - 1;
      return [Math.cos(t) * 0.62 * frac, y, Math.sin(t) * 0.62 * frac];
    } else if (shape === 2) {
      // Saturn Planet + Orbital Rings
      if (idx < N * 0.42) {
        const i = idx, M = N * 0.42;
        const phi = Math.acos(1 - 2 * (i + 0.5) / M);
        const th = Math.PI * (1 + Math.sqrt(5)) * i;
        return [0.58 * Math.sin(phi) * Math.cos(th), 0.58 * Math.cos(phi), 0.58 * Math.sin(phi) * Math.sin(th)];
      } else {
        const ang = u * Math.PI * 36;
        const rad = 0.85 + ((idx % 97) / 97) * 0.68;
        return [Math.cos(ang) * rad, Math.sin(ang * 2) * 0.04, Math.sin(ang) * rad];
      }
    } else if (shape === 3) {
      // Quantum Torus
      const a = (idx % 45) / 45 * Math.PI * 2;
      const b = Math.floor(idx / 45) / (N / 45) * Math.PI * 2;
      const R = 0.88, r = 0.36;
      return [(R + r * Math.cos(a)) * Math.cos(b), r * Math.sin(a), (R + r * Math.cos(a)) * Math.sin(b)];
    } else {
      // 3D Cyber Hypercube lattice
      const side = 9;
      const ix = (idx % side) / (side - 1) * 2 - 1;
      const iy = (Math.floor(idx / side) % side) / (side - 1) * 2 - 1;
      const iz = (Math.floor(idx / (side * side)) % side) / (side - 1) * 2 - 1;
      return [ix * 0.85, iy * 0.85, iz * 0.85];
    }
  }

  function init() {
    if (!pts.length) {
      for (let i = 0; i < N; i++) {
        const [tx, ty, tz] = targetFor(i, S.holoShape);
        pts.push({ x: (Math.random() - 0.5) * 3, y: (Math.random() - 0.5) * 3, z: (Math.random() - 0.5) * 3, tx, ty, tz, isSec: i % 3 === 0 });
      }
    } else {
      morphTo(S.holoShape);
    }
  }

  function morphTo(shapeIdx) {
    S.holoShape = (shapeIdx + SHAPE_NAMES.length) % SHAPE_NAMES.length;
    for (let i = 0; i < pts.length; i++) {
      const [tx, ty, tz] = targetFor(i, S.holoShape);
      pts[i].tx = tx; pts[i].ty = ty; pts[i].tz = tz;
    }
    document.querySelectorAll('#holoToolbar .sub-btn').forEach((b, i) => b.classList.toggle('active', i === S.holoShape));
  }

  function render(ctx, t, hands, st, spd) {
    const W = ctx.canvas.width, H = ctx.canvas.height;
    if (st.frozen) return;
    ctx.fillStyle = bgColor(0.28);
    ctx.fillRect(0, 0, W, H);

    // Subtle glowing orbital grid horizon
    ctx.save();
    ctx.strokeStyle = `rgba(${T().pri}, 0.08)`;
    ctx.lineWidth = 1;
    const cx = W * 0.5, cy = H * 0.52;
    ctx.beginPath(); ctx.ellipse(cx, cy + H * 0.24, W * 0.34, H * 0.08, 0, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.ellipse(cx, cy + H * 0.24, W * 0.22, H * 0.05, 0, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();

    let explodeFactor = 1.0;
    if (hands.length > 0 && hands[0].landmarks) {
      const h = hands[0];
      const palm = h.landmarks[9];
      targetRotY = ((1 - palm[0]) - 0.5) * 3.8;
      targetRotX = (palm[1] - 0.5) * 2.4;
      if (h.gesture.includes('Kara Delik')) explodeFactor = 0.32;
      else if (h.gesture.includes('Açık El')) explodeFactor = 1.15;
    } else {
      targetRotY += 0.008 * spd;
      targetRotX = 0.28 * Math.sin(t * 0.0007);
    }

    rotX += (targetRotX - rotX) * 0.09 * spd;
    rotY += (targetRotY - rotY) * 0.09 * spd;

    const cosY = Math.cos(rotY), sinY = Math.sin(rotY);
    const cosX = Math.cos(rotX), sinX = Math.sin(rotX);
    const fov = Math.min(W, H) * 0.55 * st.zoomScale;

    for (let i = 0; i < pts.length; i++) {
      const p = pts[i];
      p.x += (p.tx * explodeFactor - p.x) * 0.08 * spd;
      p.y += (p.ty * explodeFactor - p.y) * 0.08 * spd;
      p.z += (p.tz * explodeFactor - p.z) * 0.08 * spd;

      // 3D Rotate Y then X
      const x1 = p.x * cosY - p.z * sinY;
      const z1 = p.z * cosY + p.x * sinY;
      const y2 = p.y * cosX - z1 * sinX;
      const z2 = z1 * cosX + p.y * sinX + 3.2;

      if (z2 <= 0.2) continue;
      const persp = fov / z2;
      const sx = cx + x1 * persp;
      const sy = cy + y2 * persp;
      const rad = Math.max(1.1, Math.min(4.8, (2.8 / z2) * 2.2));
      const alpha = Math.max(0.15, Math.min(1.0, (4.3 - z2) * 0.42));

      ctx.beginPath();
      ctx.arc(sx, sy, rad, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${p.isSec ? T().sec : T().pri}, ${alpha})`;
      ctx.fill();
    }

    // Center holographic core glow
    const core = ctx.createRadialGradient(cx, cy, 4, cx, cy, Math.min(W, H) * 0.26);
    core.addColorStop(0, `rgba(${T().pri}, 0.14)`);
    core.addColorStop(1, 'transparent');
    ctx.fillStyle = core;
    ctx.fillRect(0, 0, W, H);
  }

  function onEvent() {
    morphTo(S.holoShape + 1);
    showComboToast('🧊 3D MORPH: ' + SHAPE_NAMES[S.holoShape]);
  }
  return { name: '🧊 3D Holo-Morph', init, render, onEvent, morphTo };
})();

/* 1 — 🎹 INTERACTIVE AIR SYNTH & VIRTUAL THEREMIN (NEW IN v7.0!) */
const airSynth = (() => {
  const KEYS = [
    { note: 'C4', freq: 261.63 }, { note: 'D4', freq: 293.66 },
    { note: 'E4', freq: 329.63 }, { note: 'F4', freq: 349.23 },
    { note: 'G4', freq: 392.00 }, { note: 'A4', freq: 440.00 },
    { note: 'B4', freq: 493.88 }, { note: 'C5', freq: 523.25 }
  ];
  let keyGlow = Array(8).fill(0);
  let lastKeyByHand = {};
  let ripples = [];

  function init() { keyGlow = Array(8).fill(0); ripples = []; }

  function render(ctx, t, hands, st, spd) {
    const W = ctx.canvas.width, H = ctx.canvas.height;
    ctx.fillStyle = bgColor(0.32);
    ctx.fillRect(0, 0, W, H);

    // 1. Live Audio Spectrum Visualizer Bars in Upper Half
    const spec = SFX.getSpectrum();
    const bars = 36;
    const barW = (W - 60) / bars;
    for (let i = 0; i < bars; i++) {
      const kMap = Math.min(7, Math.floor((i / bars) * 8));
      const keyBoost = keyGlow[kMap] * (0.45 + 0.35 * Math.abs(Math.sin(t * 0.012 + i * 0.7)));
      const fftVal = spec ? (spec[i] / 255) : 0;
      const val = Math.max(fftVal, keyBoost, 0.08 + 0.07 * Math.sin(t * 0.004 + i * 0.45));
      const bh = Math.max(8, val * H * 0.36);
      const bx = 30 + i * barW;
      const by = H * 0.50 - bh;
      const grad = ctx.createLinearGradient(bx, by, bx, H * 0.50);
      grad.addColorStop(0, `rgba(${T().sec}, 0.85)`);
      grad.addColorStop(1, `rgba(${T().pri}, 0.35)`);
      ctx.fillStyle = grad;
      ctx.fillRect(bx, by, Math.max(2, barW - 4), bh);
    }

    if (S.synthMode === 'piano') {
      SFX.setTheremin(false);
      // 8 Glowing Holographic Piano Keys in Lower Zone
      const padX = Math.max(18, W * 0.05);
      const topY = H * 0.54;
      const keyH = H * 0.31;
      const totalW = W - padX * 2;
      const kw = totalW / KEYS.length;

      // Detect fingertips hovering over keys
      for (const h of hands) {
        if (!h.landmarks) continue;
        const tip = h.landmarks[8];
        const fx = (1 - tip[0]) * W, fy = tip[1] * H;
        const kIdx = Math.floor((fx - padX) / kw);
        const hKey = h.type;
        if (kIdx >= 0 && kIdx < KEYS.length && fy >= topY - 40 && fy <= topY + keyH + 30) {
          keyGlow[kIdx] = 1.0;
          if (lastKeyByHand[hKey] !== kIdx) {
            lastKeyByHand[hKey] = kIdx;
            SFX.playPianoNote(KEYS[kIdx].freq);
            document.getElementById('synthNoteReadout').textContent = `${KEYS[kIdx].note} · ${KEYS[kIdx].freq.toFixed(1)} Hz`;
            ripples.push({ x: padX + (kIdx + 0.5) * kw, y: topY, r: 8, max: 130, a: 0.9 });
          }
        } else {
          lastKeyByHand[hKey] = -1;
        }
        // Draw glowing finger cursor on stage
        ctx.beginPath();
        ctx.arc(fx, fy, 11, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${T().pri}, 0.9)`;
        ctx.shadowColor = `rgb(${T().pri})`;
        ctx.shadowBlur = 16;
        ctx.fill();
        ctx.shadowBlur = 0;
      }

      for (let i = 0; i < KEYS.length; i++) {
        keyGlow[i] *= 0.91;
        const x = padX + i * kw + 4;
        const w = kw - 8;
        const g = keyGlow[i];
        ctx.save();
        ctx.fillStyle = g > 0.08 ? `rgba(${T().pri}, ${0.18 + g * 0.55})` : 'rgba(255,255,255,0.04)';
        ctx.strokeStyle = g > 0.08 ? `rgb(${T().pri})` : `rgba(${T().pri}, 0.35)`;
        ctx.lineWidth = g > 0.08 ? 2.5 : 1.2;
        if (g > 0.1) { ctx.shadowColor = `rgb(${T().pri})`; ctx.shadowBlur = 22; }
        ctx.beginPath();
        ctx.roundRect(x, topY, w, keyH, 12);
        ctx.fill(); ctx.stroke();

        ctx.fillStyle = g > 0.2 ? '#fff' : '#cbd5e1';
        ctx.font = '700 15px "JetBrains Mono", monospace';
        ctx.textAlign = 'center';
        ctx.fillText(KEYS[i].note, x + w * 0.5, topY + keyH - 22);
        ctx.font = '500 10px "JetBrains Mono", monospace';
        ctx.fillStyle = 'rgba(255,255,255,0.45)';
        ctx.fillText(Math.round(KEYS[i].freq) + 'Hz', x + w * 0.5, topY + keyH - 8);
        ctx.restore();
      }
    } else {
      // Virtual Theremin Mode (Continuous Frequency Field)
      ctx.strokeStyle = `rgba(${T().pri}, 0.14)`;
      ctx.lineWidth = 1;
      for (let x = 0; x < W; x += W / 8) { ctx.beginPath(); ctx.moveTo(x, H * 0.52); ctx.lineTo(x, H * 0.88); ctx.stroke(); }

      if (hands.length > 0 && hands[0].landmarks) {
        const tip = hands[0].landmarks[8];
        const fx = (1 - tip[0]) * W, fy = tip[1] * H;
        const freq = 160 + (1 - tip[0]) * 780;
        const vol = Math.max(0.02, Math.min(0.18, (1 - tip[1]) * 0.2));
        SFX.setTheremin(true, freq, vol);
        document.getElementById('synthNoteReadout').textContent = `THEREMIN · ${Math.round(freq)} Hz`;

        // Glowing frequency crosshair + sine wave ribbon
        ctx.save();
        ctx.strokeStyle = `rgb(${T().pri})`;
        ctx.lineWidth = 2.5;
        ctx.shadowColor = `rgb(${T().pri})`;
        ctx.shadowBlur = 16;
        ctx.beginPath();
        for (let x = 20; x < W - 20; x += 6) {
          const y = H * 0.7 + Math.sin(x * (freq / 12000) + t * 0.015) * (vol * 320);
          x === 20 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
        }
        ctx.stroke();

        ctx.beginPath(); ctx.arc(fx, fy, 16, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${T().sec}, 0.75)`; ctx.fill();
        ctx.restore();
      } else {
        SFX.setTheremin(false);
      }
    }

    // Ripples
    ripples = ripples.filter(r => r.r < r.max);
    for (const r of ripples) {
      r.r += 4.2 * spd; r.a *= 0.92;
      ctx.beginPath(); ctx.arc(r.x, r.y, r.r, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(${T().pri}, ${r.a})`; ctx.lineWidth = 2; ctx.stroke();
    }
  }

  function onEvent() {
    KEYS.forEach((k, i) => setTimeout(() => SFX.playPianoNote(k.freq), i * 60));
  }
  return { name: '🎹 Air Synth', init, render, onEvent };
})();

/* 2 — 🌌 Kozmik Alan */
const cosmic = (() => {
  let stars = [], W = 0, H = 0;
  function init(w, h) {
    W = w; H = h; stars = [];
    for (let i = 0; i < 250; i++) {
      stars.push({
        x: Math.random() * w, y: Math.random() * h,
        r: 0.5 + Math.random() * 2.2,
        vx: (Math.random() - 0.5) * 0.3, vy: (Math.random() - 0.5) * 0.3,
        a: 0.25 + Math.random() * 0.75, ph: Math.random() * Math.PI * 2
      });
    }
  }
  function render(ctx, t, hands, st, spd) {
    W = ctx.canvas.width; H = ctx.canvas.height;
    if (st.frozen) return;
    ctx.fillStyle = bgColor(0.24); ctx.fillRect(0, 0, W, H);
    ctx.save();
    ctx.translate(W * 0.5, H * 0.5); ctx.scale(st.zoomScale, st.zoomScale); ctx.translate(-W * 0.5, -H * 0.5);
    for (const h of hands) {
      if (!h.landmarks) continue;
      const lm = h.landmarks[8];
      const hx = (1 - lm[0]) * W, hy = lm[1] * H;
      const isBH = h.gesture.includes('Kara Delik');
      const col = isBH ? '255,40,90' : (h.type === 'Right' ? T().pri : T().sec);
      const gr = ctx.createRadialGradient(hx, hy, 0, hx, hy, isBH ? 280 : 210);
      gr.addColorStop(0, `rgba(${col}, ${isBH ? 0.28 : 0.16})`);
      gr.addColorStop(1, 'transparent');
      ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H);
      for (const s of stars) {
        const dx = hx - s.x, dy = hy - s.y, d = Math.hypot(dx, dy) + 1;
        if (d < 240) {
          const pull = isBH ? 0.45 : 0.16;
          s.vx += (dx / d) * pull * spd; s.vy += (dy / d) * pull * spd;
          if (isBH) { s.vx += (-dy / d) * 0.25 * spd; s.vy += (dx / d) * 0.25 * spd; }
        }
      }
    }
    for (const s of stars) {
      s.x += s.vx * spd; s.y += s.vy * spd;
      s.vx *= 0.985; s.vy *= 0.985; s.ph += 0.02 * spd;
      if (s.x < 0) s.x = W; if (s.x > W) s.x = 0;
      if (s.y < 0) s.y = H; if (s.y > H) s.y = 0;
      ctx.beginPath(); ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${T().pri}, ${s.a * (0.6 + 0.4 * Math.sin(s.ph))})`;
      ctx.fill();
    }
    ctx.restore();
  }
  function onEvent() {
    for (let i = 0; i < 55; i++) stars.push({ x: W * 0.5, y: H * 0.5, r: 2.6, vx: (Math.random() - 0.5) * 10, vy: (Math.random() - 0.5) * 10, a: 1, ph: 0 });
    if (stars.length > 330) stars.splice(0, stars.length - 250);
  }
  return { name: '🌌 Kozmik', init, render, onEvent };
})();

/* 3 — 🧬 Kuantum Sinir Ağı */
const quantum = (() => {
  let nodes = [], W = 0, H = 0;
  function init(w, h) {
    W = w; H = h; nodes = [];
    const cnt = Math.min(78, Math.floor((w * h) / 11000) + 38);
    for (let i = 0; i < cnt; i++) {
      nodes.push({ x: Math.random() * w, y: Math.random() * h, vx: (Math.random() - 0.5) * 1.2, vy: (Math.random() - 0.5) * 1.2, r: 2 + Math.random() * 2.5 });
    }
  }
  function render(ctx, t, hands, st, spd) {
    W = ctx.canvas.width; H = ctx.canvas.height;
    if (st.frozen) return;
    ctx.fillStyle = bgColor(0.26); ctx.fillRect(0, 0, W, H);
    for (const n of nodes) {
      n.x += n.vx * spd; n.y += n.vy * spd;
      if (n.x < 0 || n.x > W) n.vx *= -1;
      if (n.y < 0 || n.y > H) n.vy *= -1;
    }
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const d = Math.hypot(nodes[i].x - nodes[j].x, nodes[i].y - nodes[j].y);
        if (d < 130) {
          ctx.beginPath(); ctx.moveTo(nodes[i].x, nodes[i].y); ctx.lineTo(nodes[j].x, nodes[j].y);
          ctx.strokeStyle = `rgba(${T().pri}, ${(1 - d / 130) * 0.28})`;
          ctx.lineWidth = 1; ctx.stroke();
        }
      }
      ctx.beginPath(); ctx.arc(nodes[i].x, nodes[i].y, nodes[i].r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${T().pri}, 0.85)`; ctx.fill();
    }
    for (const h of hands) {
      if (!h.landmarks) continue;
      const col = h.type === 'Right' ? T().pri : T().sec;
      for (const tipIdx of [4, 8, 12, 16, 20]) {
        const lm = h.landmarks[tipIdx];
        const fx = (1 - lm[0]) * W, fy = lm[1] * H;
        for (const n of nodes) {
          const d = Math.hypot(fx - n.x, fy - n.y);
          if (d < 165) {
            ctx.beginPath(); ctx.moveTo(fx, fy); ctx.lineTo(n.x, n.y);
            ctx.strokeStyle = `rgba(${col}, ${(1 - d / 165) * 0.78})`;
            ctx.lineWidth = 1.6; ctx.stroke();
          }
        }
      }
    }
  }
  function onEvent() { nodes.forEach(n => { n.vx *= 2.5; n.vy *= 2.5; }); setTimeout(() => nodes.forEach(n => { n.vx *= 0.4; n.vy *= 0.4; }), 500); }
  return { name: '🧬 Kuantum Ağ', init, render, onEvent };
})();

/* 4 — 💻 Matrix Kodu */
const matrix = (() => {
  let cols = [], W = 0, H = 0;
  const CHARS = 'アウカキクケ0123456789ABCDEFGHアイ@#$%&*';
  const FS = 15;
  function init(w, h) {
    W = w; H = h; cols = [];
    for (let i = 0; i < Math.floor(w / FS); i++) cols.push({ y: Math.random() * (h / FS), sp: 0.5 + Math.random() * 1.6, bright: Math.random() > 0.8 });
  }
  function render(ctx, t, hands, st, spd) {
    W = ctx.canvas.width; H = ctx.canvas.height;
    if (st.frozen) return;
    ctx.fillStyle = bgColor(0.22); ctx.fillRect(0, 0, W, H);
    ctx.font = `${FS}px 'JetBrains Mono', monospace`;
    for (let i = 0; i < cols.length; i++) {
      const c = cols[i]; const x = i * FS, y = c.y * FS;
      const ch = CHARS[Math.floor(Math.random() * CHARS.length)];
      ctx.fillStyle = c.bright ? '#fff' : `rgba(${T().pri}, 0.86)`;
      ctx.fillText(ch, x, y);
      c.y += c.sp * spd;
      if (y > H + FS) c.y = Math.random() * -15;
    }
  }
  function onEvent() { cols.forEach(c => c.sp = 3.0); setTimeout(() => cols.forEach(c => c.sp = 0.5 + Math.random() * 1.5), 600); }
  return { name: '💻 Matrix', init, render, onEvent };
})();

/* 5 — 🔥 Ateş Fırtınası */
const fireScene = (() => {
  let parts = [], W = 0, H = 0;
  function init(w, h) { W = w; H = h; parts = []; }
  function sp(x, y, hot) {
    return { x, y, vx: (Math.random() - 0.5) * (hot ? 7.5 : 3), vy: -(Math.random() * (hot ? 9.5 : 4.5) + 1.5), life: 1, dec: hot ? 0.025 : 0.015, sz: 4 + Math.random() * (hot ? 19 : 10), hue: Math.random() * 35 + 4 };
  }
  function render(ctx, t, hands, st, spd) {
    W = ctx.canvas.width; H = ctx.canvas.height;
    if (st.frozen) return;
    ctx.fillStyle = bgColor(0.28); ctx.fillRect(0, 0, W, H);
    for (let i = 0; i < 6; i++) parts.push(sp(Math.random() * W, H, false));
    for (const h of hands) {
      if (!h.landmarks) continue;
      const m = h.landmarks[8];
      for (let i = 0; i < 8; i++) parts.push(sp((1 - m[0]) * W, m[1] * H, true));
    }
    parts = parts.filter(p => p.life > 0);
    for (const p of parts) {
      p.x += p.vx * spd; p.y += p.vy * spd; p.life -= p.dec * spd;
      const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.sz);
      g.addColorStop(0, `hsla(${p.hue}, 100%, 65%, ${p.life})`);
      g.addColorStop(1, 'transparent');
      ctx.fillStyle = g; ctx.fillRect(p.x - p.sz, p.y - p.sz, p.sz * 2, p.sz * 2);
    }
    if (parts.length > 850) parts.splice(0, parts.length - 850);
  }
  function onEvent() { for (let i = 0; i < 95; i++) parts.push(sp(W * 0.5, H * 0.5, true)); }
  return { name: '🔥 Ateş', init, render, onEvent };
})();

/* 6 — 🌊 Okyanus */
const ocean = (() => {
  let ripples = [], W = 0, H = 0;
  function init(w, h) { W = w; H = h; ripples = []; }
  function render(ctx, t, hands, st, spd) {
    W = ctx.canvas.width; H = ctx.canvas.height;
    if (st.frozen) return;
    ctx.fillStyle = bgColor(0.28); ctx.fillRect(0, 0, W, H);
    for (const h of hands) {
      if (!h.landmarks) continue;
      const tip = h.landmarks[8];
      ripples.push({ x: (1 - tip[0]) * W, y: tip[1] * H, r: 2, max: 140, a: 0.55 });
    }
    for (let i = 0; i < 4; i++) {
      const ph = (t / 1000) * (0.45 + i * 0.1) * spd + i;
      const amp = 18 + i * 9, yb = H * 0.35 + i * H * 0.12;
      ctx.beginPath();
      for (let x = 0; x <= W; x += 6) {
        const y = yb + Math.sin(x * 0.007 + ph) * amp;
        x === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
      }
      ctx.lineTo(W, H); ctx.lineTo(0, H); ctx.closePath();
      ctx.fillStyle = `rgba(${T().pri}, ${0.12 - i * 0.02})`; ctx.fill();
    }
    ripples = ripples.filter(r => r.r < r.max);
    for (const r of ripples) {
      r.r += 2.6 * spd; r.a *= 0.94;
      ctx.beginPath(); ctx.arc(r.x, r.y, r.r, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(${T().pri}, ${r.a})`; ctx.lineWidth = 1.6; ctx.stroke();
    }
  }
  function onEvent() { for (let i = 0; i < 6; i++) ripples.push({ x: Math.random() * W, y: Math.random() * H, r: 2, max: 220, a: 0.85 }); }
  return { name: '🌊 Okyanus', init, render, onEvent };
})();

/* 7 — 🏙️ Neon Şehir */
const neon = (() => {
  let trails = [], W = 0, H = 0;
  function init(w, h) { W = w; H = h; trails = []; }
  function render(ctx, t, hands, st, spd) {
    W = ctx.canvas.width; H = ctx.canvas.height;
    if (st.frozen) return;
    ctx.fillStyle = bgColor(0.28); ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = `rgba(${T().sec}, 0.11)`; ctx.lineWidth = 1;
    for (let x = 0; x < W; x += 60) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 0; y < H; y += 60) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    for (const h of hands) {
      if (!h.landmarks) continue;
      const tip = h.landmarks[8];
      const col = h.type === 'Right' ? T().pri : T().sec;
      trails.push({ x: (1 - tip[0]) * W, y: tip[1] * H, col, a: 1, r: 11 });
    }
    trails = trails.filter(tr => tr.a > 0.04);
    for (const tr of trails) {
      tr.a *= 0.91;
      ctx.beginPath(); ctx.arc(tr.x, tr.y, tr.r * tr.a, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${tr.col}, ${tr.a * 0.65})`; ctx.fill();
    }
  }
  function onEvent() { for (let i = 0; i < 25; i++) trails.push({ x: Math.random() * W, y: Math.random() * H, col: T().pri, a: 1, r: 16 }); }
  return { name: '🏙️ Neon', init, render, onEvent };
})();

const SCENES = [holoMorph, airSynth, cosmic, quantum, matrix, fireScene, ocean, neon];

/* ═══════════ SPECIAL GESTURE VFX ═══════════════════════════════ */
function renderSpecialVFX(ctx, t, hands, spd) {
  const W = ctx.canvas.width, H = ctx.canvas.height;

  S.projectiles = S.projectiles.filter(p => p.life > 0);
  for (const p of S.projectiles) {
    p.x += p.vx * spd; p.y += p.vy * spd; p.life -= 0.025 * spd;
    ctx.save();
    if (p.kind === 'laser') {
      ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(p.x - p.vx * 2.2, p.y - p.vy * 2.2);
      ctx.strokeStyle = `rgba(${T().pri}, ${p.life})`; ctx.lineWidth = 5;
      ctx.shadowColor = `rgb(${T().pri})`; ctx.shadowBlur = 16; ctx.stroke();
    } else if (p.kind === 'web') {
      ctx.strokeStyle = `rgba(240, 248, 255, ${p.life * 0.85})`; ctx.lineWidth = 1.8;
      ctx.beginPath(); ctx.moveTo(p.ox, p.oy); ctx.lineTo(p.x, p.y); ctx.stroke();
      ctx.beginPath(); ctx.arc(p.x, p.y, (1 - p.life) * 45, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.restore();
  }

  for (const h of hands) {
    if (!h.landmarks) continue;
    const palm = h.landmarks[9];
    const px = (1 - palm[0]) * W, py = palm[1] * H;
    const col = h.type === 'Right' ? T().pri : T().sec;

    if (h.gesture.includes('Kalkan')) {
      ctx.save(); ctx.translate(px, py); ctx.rotate(t * 0.0025);
      for (const radius of [68, 92]) {
        ctx.beginPath();
        for (let i = 0; i < 6; i++) {
          const ang = (i * Math.PI) / 3;
          const hx = Math.cos(ang) * radius, hy = Math.sin(ang) * radius;
          i === 0 ? ctx.moveTo(hx, hy) : ctx.lineTo(hx, hy);
        }
        ctx.closePath(); ctx.strokeStyle = `rgba(${col}, 0.78)`; ctx.lineWidth = 2.6;
        ctx.shadowColor = `rgb(${col})`; ctx.shadowBlur = 16; ctx.stroke();
      }
      ctx.restore();
    } else if (h.gesture.includes('OK Portal')) {
      const idx = h.landmarks[8];
      const ox = (1 - idx[0]) * W, oy = idx[1] * H;
      ctx.save(); ctx.translate(ox, oy); ctx.rotate(-t * 0.005);
      ctx.beginPath(); ctx.arc(0, 0, 58, 0, Math.PI * 1.65);
      ctx.strokeStyle = `rgb(${T().pri})`; ctx.lineWidth = 4;
      ctx.shadowColor = `rgb(${T().pri})`; ctx.shadowBlur = 20; ctx.stroke();
      ctx.restore();
    }
  }

  const combo = S.handData.combo;
  if (combo && combo.type === 'energy_sphere') {
    const cx = (1 - combo.x) * W, cy = combo.y * H;
    const rad = Math.max(38, Math.min(220, combo.radius * W * 0.44));
    ctx.save();
    const grad = ctx.createRadialGradient(cx, cy, 4, cx, cy, rad);
    grad.addColorStop(0, '#ffffff');
    grad.addColorStop(0.35, `rgba(${T().pri}, 0.92)`);
    grad.addColorStop(0.75, `rgba(${T().sec}, 0.45)`);
    grad.addColorStop(1, 'transparent');
    ctx.fillStyle = grad;
    ctx.beginPath(); ctx.arc(cx, cy, rad, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 2;
    for (let a = 0; a < 5; a++) {
      const ang = t * 0.01 + a * 1.25;
      ctx.beginPath();
      ctx.arc(cx, cy, rad * (0.55 + 0.15 * Math.sin(t * 0.02 + a)), ang, ang + 0.7);
      ctx.stroke();
    }
    ctx.restore();
  }
}

/* ═══════════ UI BUILDERS, CONTEXT TOOLBARS & EVENT LOG ═════════ */
function logEvent(msg) {
  const el = document.getElementById('eventLog');
  if (!el) return;
  const now = new Date();
  const ts = now.toTimeString().slice(0, 8);
  const row = document.createElement('div');
  row.textContent = `[${ts}] ${msg}`;
  el.prepend(row);
  while (el.children.length > 6) el.removeChild(el.lastChild);
}

function setHoloShape(idx) {
  holoMorph.morphTo(idx);
  SFX.portal();
}

function setSynthMode(mode) {
  S.synthMode = mode;
  document.getElementById('btnSynthPiano').classList.toggle('active', mode === 'piano');
  document.getElementById('btnSynthTheremin').classList.toggle('active', mode === 'theremin');
  if (mode === 'piano') SFX.setTheremin(false);
  SFX.swipe();
}

function syncContextToolbars() {
  document.getElementById('holoToolbar').style.display = S.scene === 0 ? 'flex' : 'none';
  document.getElementById('synthToolbar').style.display = S.scene === 1 ? 'flex' : 'none';
  if (S.scene !== 1) SFX.setTheremin(false);
}

function buildUI() {
  document.getElementById('sceneSelector').innerHTML = SCENES.map((s, i) =>
    `<button class="sc-btn ${i === S.scene ? 'active' : ''}" onclick="goScene(${i})">${s.name}</button>`
  ).join('');

  document.getElementById('themeSelector').innerHTML = THEMES.map((th, i) =>
    `<button class="th-btn ${i === S.theme ? 'active' : ''}" onclick="setTheme(${i})">
      <span class="th-swatch" style="background:rgb(${th.pri});box-shadow:0 0 6px rgb(${th.pri})"></span>${th.name}
    </button>`
  ).join('');

  document.getElementById('cheatGrid').innerHTML = GESTURE_PRESETS.map((g, i) =>
    `<div class="cheat-item" onclick="selectSimGesture(${i})"><b>${g.name}</b>${g.desc}</div>`
  ).join('');

  document.getElementById('simGestBar').innerHTML = GESTURE_PRESETS.map((g, i) =>
    `<button class="sim-g-btn ${i === S.simGestureIdx ? 'active' : ''}" onclick="selectSimGesture(${i})">${g.name}</button>`
  ).join('');

  applyTheme();
  syncContextToolbars();
}

function setTheme(idx) { S.theme = (idx + THEMES.length) % THEMES.length; applyTheme(); SFX.swipe(); }
function cycleTheme() { setTheme(S.theme + 1); }

function applyTheme() {
  const th = T();
  document.documentElement.style.setProperty('--pri', th.pri);
  document.documentElement.style.setProperty('--sec', th.sec);
  document.querySelectorAll('.th-btn').forEach((b, i) => b.classList.toggle('active', i === S.theme));
  const bgLayer = document.getElementById('themeBgLayer');
  if (bgLayer && th.tex) bgLayer.style.backgroundImage = `url('${th.tex}')`;
  SFX.setDroneFreq(th.freq);
}

function showComboToast(txt) {
  const el = document.getElementById('comboToast');
  el.textContent = txt;
  el.classList.add('show');
  clearTimeout(el._tm);
  el._tm = setTimeout(() => el.classList.remove('show'), 1150);
  logEvent(txt);
}

function resize() {
  const camRect = document.getElementById('camZone').getBoundingClientRect();
  const scRect  = document.getElementById('sceneZone').getBoundingClientRect();
  handC.width   = Math.max(10, Math.floor(camRect.width));
  handC.height  = Math.max(10, Math.floor(camRect.height));
  sceneC.width  = Math.max(10, Math.floor(scRect.width));
  sceneC.height = Math.max(10, Math.floor(scRect.height));
  drawC.width   = sceneC.width;
  drawC.height  = sceneC.height;
  SCENES[S.scene].init && SCENES[S.scene].init(sceneC.width, sceneC.height);
}
window.addEventListener('resize', resize);

function setFrozen(flag, silent = false) {
  const prev = S.frozen;
  S.frozen = !!flag;
  S.fistHoldStart = 0;
  S.freezeCooldownUntil = Date.now() + 850;
  document.getElementById('frozenBadge').style.display = S.frozen ? 'block' : 'none';
  document.getElementById('frostOverlay').classList.toggle('active', S.frozen);
  const btn = document.getElementById('btnFreezeToggle');
  if (btn) {
    btn.classList.toggle('active', S.frozen);
    btn.innerHTML = S.frozen ? '▶️ <span>Devam</span>' : '❄️ <span data-i18n="freeze">Dondur</span>';
  }
  if (!silent && prev !== S.frozen) {
    if (S.frozen) { SFX.freeze(); showComboToast('❄️ ZAMAN DONDURULDU'); }
    else { SFX.swipe(); showComboToast('▶️ ZAMAN DEVAM EDİYOR'); }
  }
}

window.addEventListener('keydown', e => {
  if (e.code === 'Space' && e.target.tagName !== 'INPUT' && e.target.tagName !== 'SELECT') {
    e.preventDefault();
    setFrozen(!S.frozen);
  }
});

function goScene(idx) {
  if (S.frozen) setFrozen(false, true);
  S.scene = (idx + SCENES.length) % SCENES.length;
  SCENES[S.scene].init(sceneC.width, sceneC.height);
  document.querySelectorAll('.sc-btn').forEach((b, i) => b.classList.toggle('active', i === S.scene));
  syncContextToolbars();
  SFX.swipe();
  const fl = document.getElementById('flash');
  fl.style.background = `radial-gradient(circle, rgba(${T().pri}, 0.35), transparent)`;
  fl.style.opacity = '1';
  setTimeout(() => fl.style.opacity = '0', 170);
}

/* ═══════════ VIRTUAL 21-LANDMARK HAND SIMULATOR ════════════════ */
function generateSimulatedHand(cx, cy, preset, handType = 'Right') {
  const fi = preset.fingers;
  const lms = [];
  lms[0] = [cx, Math.min(0.92, cy + 0.17), 0];
  const thOpen = fi[0] ? (handType === 'Right' ? -0.10 : 0.10) : -0.03;
  const thY = preset.down ? 0.14 : -0.02;
  lms[1] = [cx - 0.03, cy + 0.12, 0];
  lms[2] = [cx - 0.06, cy + 0.07, 0];
  lms[3] = [cx + thOpen, cy + 0.03, 0];
  lms[4] = preset.pinch < 0.2 ? [cx - 0.03, cy - 0.05, 0] : [cx + thOpen * 1.3, cy + thY, 0];
  const xOffsets = [-0.042, -0.012, 0.020, 0.052];
  for (let f = 0; f < 4; f++) {
    const base = 5 + f * 4, ox = xOffsets[f], isOpen = fi[f + 1] === 1;
    lms[base]     = [cx + ox, cy + 0.04, 0];
    lms[base + 1] = [cx + ox, cy - (isOpen ? 0.02 : 0.01), 0];
    lms[base + 2] = [cx + ox, cy - (isOpen ? 0.08 : -0.02), 0];
    lms[base + 3] = [cx + ox, cy - (isOpen ? 0.14 : -0.04), 0];
  }
  return {
    type: handType, confidence: 0.99, gesture: preset.name,
    fingers: fi, pinch: preset.pinch, finger_sum: fi.reduce((a, b) => a + b, 0), landmarks: lms
  };
}

function selectSimGesture(idx) {
  S.simGestureIdx = idx;
  document.querySelectorAll('.sim-g-btn').forEach((b, i) => b.classList.toggle('active', i === idx));
  if (S.inputMode !== 'sim') switchInputMode('sim');
  updateSimFrame();
}

function updateSimFrame() {
  if (S.inputMode !== 'sim') return;
  const preset = GESTURE_PRESETS[S.simGestureIdx];
  const hands = [];
  let combo = null;
  if (preset.twoHand === 'energy') {
    const rHand = generateSimulatedHand(Math.max(0.2, 1.0 - S.simX - 0.15), S.simY, preset, 'Right');
    const lHand = generateSimulatedHand(Math.min(0.8, 1.0 - S.simX + 0.15), S.simY, preset, 'Left');
    hands.push(rHand, lHand);
    combo = { type: 'energy_sphere', x: 1.0 - S.simX, y: S.simY, radius: 0.30 };
  } else {
    hands.push(generateSimulatedHand(1.0 - S.simX, S.simY, preset, 'Right'));
  }
  S.handData = { hands, hand_count: hands.length, volume: S.handData.volume || 50, event: null, swipe: null, combo, zoom: null };
  handleGestures(S.handData.hands, null, null, null);
  updHUD();
}

function bindSimulatorPointer(el) {
  const moveFn = (clientX, clientY) => {
    const r = el.getBoundingClientRect();
    S.simX = Math.max(0.05, Math.min(0.95, (clientX - r.left) / r.width));
    S.simY = Math.max(0.08, Math.min(0.92, (clientY - r.top) / r.height));
    if (S.inputMode === 'sim') updateSimFrame();
    if (S.manualDraw) drawPointOnScene(S.simX * sceneC.width, S.simY * sceneC.height, 'manual');
  };
  el.addEventListener('mousemove', e => moveFn(e.clientX, e.clientY));
  el.addEventListener('touchmove', e => { if (e.touches[0]) moveFn(e.touches[0].clientX, e.touches[0].clientY); }, { passive: true });
}
bindSimulatorPointer(handC);
bindSimulatorPointer(sceneC);

/* ═══════════ AIR DRAWING STUDIO ════════════════════════════════ */
const drawState = { prev: {} };
function drawPointOnScene(cx, cy, key, colStr) {
  const col = colStr || T().pri;
  if (drawState.prev[key]) {
    const speed = Math.min(1, Math.hypot(cx - drawState.prev[key].x, cy - drawState.prev[key].y) / 35);
    SFX.setDrawHum(true, speed);
    drawX.beginPath();
    drawX.moveTo(drawState.prev[key].x, drawState.prev[key].y);
    drawX.lineTo(cx, cy);
    drawX.strokeStyle = `rgba(${col}, 0.92)`;
    drawX.lineWidth = 4.5; drawX.lineCap = 'round';
    drawX.shadowColor = `rgb(${col})`; drawX.shadowBlur = 13;
    drawX.stroke(); drawX.shadowBlur = 0;
  }
  drawState.prev[key] = { x: cx, y: cy };
}

function updateDraw(hands) {
  if (!S.drawMode) { drawState.prev = {}; SFX.setDrawHum(false); return; }
  for (const h of hands) {
    if (h.gesture.includes('Zafer')) {
      const col = h.type === 'Right' ? T().pri : T().sec;
      const lm = h.landmarks[8];
      drawPointOnScene((1 - lm[0]) * drawC.width, lm[1] * drawC.height, h.type + '8', col);
    } else {
      delete drawState.prev[h.type + '8'];
    }
  }
}

function toggleManualDraw() {
  S.manualDraw = !S.manualDraw;
  document.getElementById('btnManualDraw').classList.toggle('active', S.manualDraw);
  if (!S.manualDraw) { delete drawState.prev['manual']; SFX.setDrawHum(false); }
}

function clearDrawCanvas() { drawX.clearRect(0, 0, drawC.width, drawC.height); drawState.prev = {}; SFX.swipe(); }

function saveSnapshot() {
  const out = document.createElement('canvas');
  out.width = sceneC.width; out.height = sceneC.height;
  const ox = out.getContext('2d');
  ox.drawImage(sceneC, 0, 0); ox.drawImage(drawC, 0, 0);
  const a = document.createElement('a');
  a.download = `holoflux-v7-${Date.now()}.png`;
  a.href = out.toDataURL('image/png');
  a.click();
}

/* ═══════════ ZERO-DRIFT HAND SKELETON & FPS SPARKLINE ═════════ */
const CONN = [
  [0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],[10,11],[11,12],
  [9,13],[13,14],[14,15],[15,16],[13,17],[17,18],[18,19],[19,20],[0,17]
];

function drawHands(ctx, hands) {
  const W = ctx.canvas.width, H = ctx.canvas.height;
  ctx.clearRect(0, 0, W, H);
  if (S.inputMode === 'sim') {
    ctx.strokeStyle = `rgba(${T().pri}, 0.07)`; ctx.lineWidth = 1;
    for (let x = 0; x < W; x += 26) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 0; y < H; y += 26) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
  }
  for (const h of hands) {
    if (!h.landmarks) continue;
    const col = h.type === 'Right' ? T().pri : T().sec;
    const mapped = h.landmarks.map(lm => mapCamCoord(lm[0], lm[1], W, H));
    ctx.save();
    ctx.lineWidth = 2.8; ctx.lineCap = 'round';
    ctx.shadowColor = `rgb(${col})`; ctx.shadowBlur = 11;
    ctx.strokeStyle = `rgba(${col}, 0.9)`;
    for (const [a, b] of CONN) {
      ctx.beginPath(); ctx.moveTo(mapped[a][0], mapped[a][1]); ctx.lineTo(mapped[b][0], mapped[b][1]); ctx.stroke();
    }
    // Glowing fingertip energy halos + Precision Joints
    for (let i = 0; i < mapped.length; i++) {
      const [px, py] = mapped[i];
      const isTip = i > 0 && i % 4 === 0;
      const r = i === 0 ? 6.5 : isTip ? 5.6 : 3.4;
      if (isTip) {
        ctx.beginPath(); ctx.arc(px, py, r * 1.9, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${col}, 0.22)`; ctx.fill();
      }
      ctx.beginPath(); ctx.arc(px, py, r, 0, Math.PI * 2); ctx.fillStyle = `rgb(${col})`; ctx.fill();
      ctx.beginPath(); ctx.arc(px, py, r * 0.45, 0, Math.PI * 2); ctx.fillStyle = '#fff'; ctx.fill();
    }
    ctx.restore();
  }
}

function drawSparkline() {
  const W = sparkC.width, H = sparkC.height;
  sparkX.clearRect(0, 0, W, H);
  const arr = S.fpsHistory;
  const step = W / (arr.length - 1);
  sparkX.beginPath();
  for (let i = 0; i < arr.length; i++) {
    const x = i * step;
    const y = H - Math.min(H - 3, Math.max(3, (arr[i] / 70) * (H - 6)));
    i === 0 ? sparkX.moveTo(x, y) : sparkX.lineTo(x, y);
  }
  sparkX.strokeStyle = `rgb(${T().pri})`;
  sparkX.lineWidth = 1.8;
  sparkX.stroke();
  sparkX.lineTo(W, H); sparkX.lineTo(0, H); sparkX.closePath();
  sparkX.fillStyle = `rgba(${T().pri}, 0.14)`;
  sparkX.fill();
}

/* ═══════════ GESTURE DISPATCHER ════════════════════════════════ */
function spawnHearts(count = 8) {
  const sz = document.getElementById('sceneZone');
  for (let i = 0; i < count; i++) {
    const el = document.createElement('div');
    el.style.cssText = `position:absolute;font-size:${1.4 + Math.random() * 1.1}rem;left:${12 + Math.random() * 76}%;bottom:18%;z-index:30;pointer-events:none;animation:heartFloat 1.4s ease-out forwards`;
    el.textContent = '❤️'; sz.appendChild(el); setTimeout(() => el.remove(), 1500);
  }
}

function handleGestures(hands, event, swipe, osFeedback) {
  let anyDraw = false, anySlowMo = false;
  const W = sceneC.width, H = sceneC.height;

  if (osFeedback) showComboToast(osFeedback);

  let anyFist = false, anyOpenUnfreeze = false;
  const nowMs = Date.now();

  for (const h of hands) {
    const g = h.gesture;
    const fSum = typeof h.finger_sum === 'number' ? h.finger_sum : (h.fingers ? h.fingers.reduce((a, b) => a + b, 0) : 0);
    const tip = h.landmarks[8];
    const tx = (1 - tip[0]) * W, ty = tip[1] * H;
    if (g.includes('Zafer')) anyDraw = true;
    if (g.includes('Ağır Çekim')) anySlowMo = true;
    if (g === 'Yumruk ✊' || fSum === 0) anyFist = true;
    // ANY open hand (>=3 fingers open: Open Palm, Shield, 3-Fingers, Spock) reliably unfreezes!
    if (fSum >= 3 || g === 'Açık El ✋' || g.includes('Kalkan')) anyOpenUnfreeze = true;

    if (nowMs - S.lastEvt > 520) {
      if (g.includes('Lazer Silah')) {
        S.lastEvt = Date.now(); SFX.laser();
        for (let i = 0; i < 3; i++) {
          const ang = (Math.random() - 0.5) * 0.6;
          S.projectiles.push({ kind: 'laser', x: tx, y: ty, vx: Math.cos(ang) * 18 * (h.type === 'Right' ? 1 : -1), vy: Math.sin(ang) * 14 - 4, life: 1.0 });
        }
      } else if (g.includes('Örümcek Ağı')) {
        S.lastEvt = Date.now(); SFX.spiderWeb();
        for (let a = 0; a < 5; a++) {
          const ang = (a / 5) * Math.PI * 2 + Math.random() * 0.3;
          S.projectiles.push({ kind: 'web', ox: tx, oy: ty, x: tx, y: ty, vx: Math.cos(ang) * 14, vy: Math.sin(ang) * 14, life: 1.0 });
        }
      } else if (g === 'Rock 🤘') {
        S.lastEvt = Date.now(); SFX.shockwave();
        const sz = document.getElementById('sceneZone');
        sz.style.animation = 'shake 0.4s ease'; setTimeout(() => sz.style.animation = '', 450);
        SCENES[S.scene].onEvent && SCENES[S.scene].onEvent();
      } else if (g === 'Thumbs Up 👍') {
        S.lastEvt = Date.now(); SFX.heartChime(); spawnHearts(8);
      } else if (g.includes('OK Portal')) {
        S.lastEvt = Date.now(); SFX.portal(); S.zoomScale = Math.min(2.4, S.zoomScale + 0.22);
      } else if (g.includes('Kara Delik')) {
        S.lastEvt = Date.now(); SFX.blackHole(); S.zoomScale = Math.max(0.55, S.zoomScale - 0.22);
      } else if (g.includes('Kalkan')) {
        S.lastEvt = Date.now(); SFX.shield();
      } else if (g === 'Shaka 🤙') {
        S.lastEvt = Date.now(); cycleTheme(); showComboToast('🎨 ' + T().name);
      } else if (g === 'Spock 🖖') {
        S.lastEvt = Date.now(); clearDrawCanvas(); showComboToast('🖖 TUVAL TEMİZLENDİ');
      }
    }
  }

  // Rock-solid Freeze / Unfreeze State Machine (Zero stuck state!)
  if (S.frozen && anyOpenUnfreeze && nowMs >= S.freezeCooldownUntil) {
    setFrozen(false);
  } else if (!S.frozen && anyFist && nowMs >= S.freezeCooldownUntil) {
    if (!S.fistHoldStart) S.fistHoldStart = nowMs;
    const holdTarget = S.inputMode === 'sim' ? 0 : 320;
    if (nowMs - S.fistHoldStart >= holdTarget) {
      setFrozen(true);
    }
  } else {
    S.fistHoldStart = 0;
  }

  S.drawMode = anyDraw; S.slowMo = anySlowMo;
  document.getElementById('drawBadge').style.display = S.drawMode ? 'block' : 'none';
  document.getElementById('frozenBadge').style.display = S.frozen ? 'block' : 'none';
  document.getElementById('frostOverlay').classList.toggle('active', S.frozen);
  document.getElementById('slowMoBadge').style.display = S.slowMo ? 'block' : 'none';
  updateDraw(hands);

  // Dynamic Air-Swipe Handling
  if (swipe && Date.now() - S.lastEvt > 550) {
    S.lastEvt = Date.now();
    if (swipe === 'swipe_left') { goScene(S.scene + 1); showComboToast('👈 SWIPE → ' + SCENES[S.scene].name); }
    else if (swipe === 'swipe_right') { goScene(S.scene - 1); showComboToast('👉 SWIPE ← ' + SCENES[S.scene].name); }
    else if (swipe === 'swipe_up') { cycleTheme(); showComboToast('👆 SWIPE UP: ' + T().name); }
  }

  // Two-Hand Events
  if (event && Date.now() - S.lastEvt > 650) {
    S.lastEvt = Date.now();
    if (navigator.vibrate) navigator.vibrate(45);
    if (event === 'heart_combo') { SFX.heartChime(); spawnHearts(20); showComboToast('🫶 İKİ EL KALP NOVASI!'); }
    else if (event === 'clap' || event === 'scene_next') { SFX.shockwave(); goScene(S.scene + 1); showComboToast('👏 ' + SCENES[S.scene].name); }
    else if (event === 'scene_prev') { goScene(S.scene - 1); showComboToast('✊✊ ' + SCENES[S.scene].name); }
    else if (event === 'theme_change') { cycleTheme(); showComboToast('🤙🤙 ' + T().name); }
  }
}

function updHUD() {
  const d = S.handData;
  const hCnt = d.hand_count || 0;
  document.getElementById('statHands').textContent = hCnt;
  const lockEl = document.getElementById('handLockTag');
  if (lockEl) {
    lockEl.classList.toggle('locked', hCnt > 0);
    lockEl.textContent = hCnt > 0 ? `🟢 ${hCnt} EL KİLİTLİ` : '🔍 ARANIYOR';
  }
  const firstHand = (d.hands && d.hands[0]) ? d.hands[0] : null;
  document.getElementById('statPinch').textContent = firstHand ? firstHand.pinch : '—';
  document.getElementById('statZoom').textContent = S.zoomScale.toFixed(1) + 'x';
  if (d.volume != null) {
    const v = Math.round(d.volume);
    document.getElementById('volTxt').textContent = v + '%';
    document.getElementById('volSlider').value = v;
  }
  const rHand = (d.hands || []).find(h => h.type === 'Right');
  const lHand = (d.hands || []).find(h => h.type === 'Left');
  const labels = ['B', 'İ', 'O', 'Y', 'S'];
  document.getElementById('fBarsR').innerHTML = labels.map((l, i) => `<div class="f-pill ${rHand && rHand.fingers[i] ? 'on-r' : ''}">${l}</div>`).join('');
  document.getElementById('fBarsL').innerHTML = labels.map((l, i) => `<div class="f-pill ${lHand && lHand.fingers[i] ? 'on-l' : ''}">${l}</div>`).join('');

  const chips = document.getElementById('chips');
  if (!d.hands || !d.hands.length) {
    chips.innerHTML = '<div class="chip empty">El bekleniyor… (Kameraya elinizi gösterin veya 🤖 Sanal El seçin)</div>';
  } else {
    chips.innerHTML = d.hands.map(h => `<div class="chip ${h.type === 'Right' ? 'r' : 'l'}">${h.type === 'Right' ? '✋ SAĞ' : '🤚 SOL'}: ${h.gesture}</div>`).join('');
  }
}

/* ═══════════ BACKPRESSURE-LOCKED CAMERA & WEBSOCKET ENGINE ════ */
let stream = null, sendTimer = null, ws = null;
let wsInFlight = false, lastSendTs = 0;

function sendNextFrameIfReady() {
  if (!ws || ws.readyState !== 1) return;
  const now = performance.now();
  if (wsInFlight && (now - lastSendTs < 150)) return;
  if (S.inputMode === 'webrtc' && video.videoWidth > 0 && video.videoHeight > 0) {
    wsInFlight = true; lastSendTs = now;
    // CRITICAL ZERO-DRIFT FIX: Preserve exact video aspect ratio (16:9, 4:3, or 9:16 mobile portrait!)
    const vw = video.videoWidth, vh = video.videoHeight;
    const scale = 320 / Math.max(vw, vh);
    const cw = Math.max(64, Math.round(vw * scale));
    const ch = Math.max(64, Math.round(vh * scale));
    if (capC.width !== cw || capC.height !== ch) { capC.width = cw; capC.height = ch; }
    capX.drawImage(video, 0, 0, cw, ch);
    capC.toBlob(b => {
      if (b && ws && ws.readyState === 1) b.arrayBuffer().then(a => ws.send(a));
      else wsInFlight = false;
    }, 'image/jpeg', 0.65);
  } else if (S.inputMode === 'server') {
    wsInFlight = true; lastSendTs = now;
    ws.send(JSON.stringify({ cmd: 'poll_pc_cam' }));
  }
}

async function switchInputMode(mode) {
  S.inputMode = mode; wsInFlight = false;
  document.getElementById('btnModeWeb').classList.toggle('active', mode === 'webrtc');
  document.getElementById('btnModePC').classList.toggle('active', mode === 'server');
  document.getElementById('btnModeSim').classList.toggle('active', mode === 'sim');
  document.getElementById('simHelper').style.display = mode === 'sim' ? 'flex' : 'none';
  document.getElementById('btnFlipCam').style.display = mode === 'webrtc' ? 'inline-block' : 'none';

  if (sendTimer) { clearInterval(sendTimer); sendTimer = null; }
  if (stream) { stream.getTracks().forEach(t => t.stop()); stream = null; }

  if (mode === 'webrtc') {
    video.style.display = 'block'; srvPrev.style.display = 'none';
    document.getElementById('camModeLabel').textContent = '📷 SIFIR-KAYMA KAMERA';
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: S.facingMode, width: { ideal: 640 }, height: { ideal: 480 }, frameRate: { ideal: 30 } }, audio: false
      });
      video.srcObject = stream; await video.play();
      video.style.transform = S.facingMode === 'user' ? 'scaleX(-1)' : 'none';
      sendTimer = setInterval(sendNextFrameIfReady, 30);
    } catch (err) {
      switchInputMode('sim');
    }
  } else if (mode === 'server') {
    video.style.display = 'none'; srvPrev.style.display = 'block';
    document.getElementById('camModeLabel').textContent = '💻 PC SUNUCU KAMERASI';
    sendTimer = setInterval(sendNextFrameIfReady, 40);
  } else if (mode === 'sim') {
    video.style.display = 'none'; srvPrev.style.display = 'none';
    document.getElementById('camModeLabel').textContent = '🤖 SANAL EL SİMÜLATÖRÜ';
    updateSimFrame();
  }
}

function flipCamera() { S.facingMode = S.facingMode === 'user' ? 'environment' : 'user'; if (S.inputMode === 'webrtc') switchInputMode('webrtc'); }
function togglePiP() { document.getElementById('workspace').classList.toggle('pip-mode'); setTimeout(resize, 280); }
function toggleMobileTelemetry() { document.getElementById('telemetrySidebar').classList.toggle('mobile-open'); }
function toggleAudioEngine() {
  SFX.enabled = !SFX.enabled;
  const btn = document.getElementById('btnAudioToggle');
  btn.classList.toggle('active', SFX.enabled);
  btn.textContent = SFX.enabled ? '🔊 SFX' : '🔇 SFX';
}
let ambientAudioEl = null;
function toggleAmbientDrone() {
  if (!ambientAudioEl) {
    ambientAudioEl = new Audio('/assets/ambient_cyber_loop.wav');
    ambientAudioEl.loop = true; ambientAudioEl.volume = 0.35;
  }
  const on = SFX.toggleDrone(T().freq);
  if (on) ambientAudioEl.play().catch(() => {}); else ambientAudioEl.pause();
  document.getElementById('btnAmbientToggle').classList.toggle('active', on);
}

/* ═══════════ OS SETTINGS, MACROS & QR MODALS ═══════════════════ */
function toggleOsSetting(key) {
  fetch('/api/os_control', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ toggle: key })
  }).then(r => r.json()).then(syncOsButtons).catch(() => {});
}

function syncOsButtons(cfg) {
  if (!cfg) return;
  const pairs = [
    ['btnOsMouse', 'mouse_enabled'], ['btnOsVol', 'volume_enabled'],
    ['btnOsPres', 'presentation_mode'], ['btnOsMedia', 'media_mode'],
    ['btnOsMacro', 'macros_enabled']
  ];
  for (const [id, k] of pairs) {
    const el = document.getElementById(id);
    if (!el) continue;
    el.classList.toggle('on', !!cfg[k]);
    el.textContent = cfg[k] ? 'ON' : 'OFF';
  }
}

function manualVolume(val) {
  document.getElementById('volTxt').textContent = val + '%';
  fetch('/api/os_control', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ volume: Number(val) }) }).catch(() => {});
}

function openConnectModal() {
  fetch('/api/info').then(r => r.json()).then(info => {
    const primaryUrl = info.tunnel_url || info.lan_url;
    document.getElementById('lanUrlTxt').textContent = info.lan_url;
    if (info.tunnel_url) {
      document.getElementById('tunnelBoxWrap').style.display = 'block';
      document.getElementById('tunnelUrlTxt').textContent = info.tunnel_url;
    }
    document.getElementById('qrImg').src = `https://api.qrserver.com/v1/create-qr-code/?size=180x180&data=${encodeURIComponent(primaryUrl)}`;
    document.getElementById('connectModal').style.display = 'flex';
  });
}
function closeConnectModal() { document.getElementById('connectModal').style.display = 'none'; }

function openMacroModal() {
  fetch('/api/macros').then(r => r.json()).then(data => {
    const cont = document.getElementById('macroList');
    const opts = Object.entries(data.available_actions);
    cont.innerHTML = Object.entries(data.macros).map(([g, act]) => `
      <div class="macro-row">
        <span><b>${g}</b></span>
        <select class="macro-select" onchange="saveMacro('${g}', this.value)">
          ${opts.map(([k, lbl]) => `<option value="${k}" ${k === act ? 'selected' : ''}>${lbl}</option>`).join('')}
        </select>
      </div>
    `).join('');
    document.getElementById('macroModal').style.display = 'flex';
  });
}
function saveMacro(gesture, action) {
  fetch('/api/macros', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ gesture, action }) })
    .then(() => logEvent(`Makro güncellendi: ${gesture} -> ${action}`));
}
function closeMacroModal() { document.getElementById('macroModal').style.display = 'none'; }

/* ═══════════ WEBSOCKET & 60-FPS RENDER LOOP ════════════════════ */
function connectWS() {
  const proto = location.protocol === 'https:' ? 'wss' : 'ws';
  ws = new WebSocket(`${proto}://${location.host}/ws`);
  ws.binaryType = 'arraybuffer';
  ws.onopen = () => document.getElementById('wsDot').classList.add('ok');
  ws.onclose = () => { document.getElementById('wsDot').classList.remove('ok'); wsInFlight = false; setTimeout(connectWS, 1200); };
  ws.onmessage = ev => {
    const rtt = Math.round(performance.now() - lastSendTs);
    wsInFlight = false;
    if (rtt > 0 && rtt < 500) document.getElementById('latencyLbl').textContent = rtt + 'ms';
    if (typeof ev.data === 'string' && S.inputMode !== 'sim') {
      try {
        const d = JSON.parse(ev.data);
        if (d.preview && S.inputMode === 'server') srvPrev.src = d.preview;
        S.handData = d;
        handleGestures(d.hands || [], d.event, d.swipe, d.os_feedback);
        updHUD();
        if (performance.now() - lastSendTs >= 24) sendNextFrameIfReady();
      } catch (e) {}
    }
  };
}

let fCnt = 0, lastFpsT = Date.now();
function animLoop(t) {
  requestAnimationFrame(animLoop);
  const spd = S.slowMo ? 0.25 : 1.0;
  const smoothHands = interpolateHands60FPS();
  SCENES[S.scene].render(sceneX, t, smoothHands, S, spd);
  renderSpecialVFX(sceneX, t, smoothHands, spd);
  drawHands(handX, smoothHands);

  fCnt++;
  const now = Date.now();
  if (now - lastFpsT >= 1000) {
    document.getElementById('fpsTop').textContent = fCnt + ' FPS';
    S.fpsHistory.push(fCnt);
    if (S.fpsHistory.length > 45) S.fpsHistory.shift();
    drawSparkline();
    fCnt = 0; lastFpsT = now;
  }
}

buildUI();
resize();
drawSparkline();
connectWS();
switchInputMode('webrtc');
requestAnimationFrame(animLoop);
</script>
</body>
</html>"""

# ── Server-Side Local PC Camera Fallback ───────────────────────────────────
PC_CAM_LOCK = threading.Lock()
PC_CAM = None

def get_pc_camera_frame() -> np.ndarray:
    global PC_CAM
    with PC_CAM_LOCK:
        if PC_CAM is None or not PC_CAM.isOpened():
            for idx in range(3):
                cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
                if cap.isOpened():
                    ret, frm = cap.read()
                    if ret and frm is not None:
                        PC_CAM = cap
                        break
                    cap.release()
        if PC_CAM and PC_CAM.isOpened():
            ret, frm = PC_CAM.read()
            if ret and frm is not None:
                return frm
    demo = np.zeros((192, 256, 3), dtype=np.uint8)
    demo[:, :] = (16, 20, 34)
    cv2.putText(demo, "PC KAMERA YOK", (45, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 242, 254), 2)
    cv2.putText(demo, "Sanal El Modunu Secin", (38, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 190, 210), 1)
    return demo

# ── Flask App & Routes ─────────────────────────────────────────────────────
app = Flask(__name__)
sock = Sock(app)

@app.route("/")
def index():
    return HTML

@app.route("/assets/<path:filename>")
def serve_assets(filename):
    return send_from_directory(ASSETS_DIR, filename)

@app.route("/api/info")
def api_info():
    lan_ip = get_local_ip()
    return jsonify({
        "version": "7.1.0",
        "lan_url": f"http://{lan_ip}:8009",
        "tunnel_url": get_tunnel_url(),
        "os_control": OS_CONTROL_SETTINGS,
        "volume": get_vol()
    })

@app.route("/api/os_control", methods=["POST"])
def api_os_control():
    data = request.get_json(silent=True) or {}
    if "toggle" in data and data["toggle"] in OS_CONTROL_SETTINGS:
        k = data["toggle"]
        OS_CONTROL_SETTINGS[k] = not OS_CONTROL_SETTINGS[k]
    if "volume" in data:
        set_vol(float(data["volume"]))
    return jsonify(OS_CONTROL_SETTINGS)

@app.route("/api/macros", methods=["GET", "POST"])
def api_macros():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        g = data.get("gesture")
        act = data.get("action")
        if g in CUSTOM_MACROS and act in MACRO_ACTIONS:
            CUSTOM_MACROS[g] = act
    return jsonify({
        "macros": CUSTOM_MACROS,
        "available_actions": {k: v[0] for k, v in MACRO_ACTIONS.items()}
    })

@sock.route("/ws")
def ws_handler(ws_conn):
    state = ConnState()
    while True:
        try:
            data = ws_conn.receive(timeout=10)
        except Exception:
            break
        if data is None:
            break
        try:
            if isinstance(data, (bytes, bytearray)):
                result = process_jpeg_bytes(bytes(data), state)
                if result:
                    ws_conn.send(json.dumps(result))
            elif isinstance(data, str):
                msg = json.loads(data)
                if msg.get("cmd") == "poll_pc_cam":
                    frm = get_pc_camera_frame()
                    result = process_bgr_frame(frm, state, include_preview=True)
                    ws_conn.send(json.dumps(result))
        except Exception as e:
            log.error(f"WS işleme hatası: {e}")

def run_server():
    lan_ip = get_local_ip()
    log.info("=" * 64)
    log.info("  HOLOFLUX GESTURE ENGINE v7.1 (ZERO-DRIFT & AIR-SYNTH EDITION)")
    log.info(f"  💻 Bilgisayar (Local) : http://localhost:8009")
    log.info(f"  📱 Yerel Ağ (Wi-Fi)   : http://{lan_ip}:8009")
    log.info("=" * 64)
    app.run(host="0.0.0.0", port=8009, debug=False, use_reloader=False, threaded=True)

if __name__ == "__main__":
    run_server()
