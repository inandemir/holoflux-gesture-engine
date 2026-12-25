import pyautogui

# Camera Settings
CAMERA_INDEX = 0
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
TARGET_FPS = 60

# MediaPipe Configuration
MAX_NUM_HANDS = 2
MIN_DETECTION_CONFIDENCE = 0.50
MIN_TRACKING_CONFIDENCE = 0.50

# Mouse Controller Settings
SCREEN_WIDTH, SCREEN_HEIGHT = pyautogui.size()
MOUSE_SMOOTHING_ALPHA = 0.25  # Exponential Moving Average (EMA) alpha (0.0 to 1.0)
FRAME_MARGIN_X = 150  # Boundary margins for mouse mapping
FRAME_MARGIN_Y = 100
CLICK_DISTANCE_THRESHOLD = 30  # Pixel distance threshold between index tip & thumb tip for click
DOUBLE_CLICK_INTERVAL = 0.35   # Time window in seconds for double click

# Volume Controller Settings
VOLUME_MIN_DIST = 25   # Pixel distance corresponding to 0% volume
VOLUME_MAX_DIST = 200  # Pixel distance corresponding to 100% volume
VOLUME_CHANGE_STEP = 2 # Minimum % difference before updating master volume

# Web Stream Settings
WEB_HOST = "0.0.0.0"
WEB_PORT = 8009

# HUD UI Design System (BGR format for OpenCV)
COLOR_BG_PANEL = (20, 24, 36)      # Dark Panel Background
COLOR_TEXT_PRIMARY = (255, 255, 255)# White
COLOR_TEXT_SECONDARY = (180, 190, 200) # Muted Gray
COLOR_NEON_CYAN = (254, 242, 0)    # BGR for Neon Cyan (#00F2FE)
COLOR_NEON_PURPLE = (254, 172, 79) # BGR for Neon Purple (#4FACFE)
COLOR_EMERALD = (161, 242, 0)     # BGR for Emerald (#00F2A1)
COLOR_CRIMSON = (85, 0, 255)      # BGR for Crimson (#FF0055)
COLOR_AMBER = (0, 165, 255)       # BGR for Amber/Orange
COLOR_JOINT = (0, 255, 255)        # Yellow joints
COLOR_CONNECTION = (255, 100, 0)   # Blue connection lines
