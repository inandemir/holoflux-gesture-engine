import cv2
import time
import base64
import numpy as np
import threading
from typing import Tuple
from flask import Flask, render_template_string, Response, jsonify, request
from config import WEB_HOST, WEB_PORT
from logger import logger

HTML_DASHBOARD = """
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>HoloFlux Mobile Gesture Control</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap" rel="stylesheet">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; font-family: 'Outfit', -apple-system, sans-serif; }
        body { background: #0b0e14; color: #e2e8f0; min-height: 100vh; display: flex; flex-direction: column; }
        
        header {
            background: rgba(20, 24, 36, 0.95);
            backdrop-filter: blur(12px);
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            padding: 0.8rem 1.2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .brand { display: flex; align-items: center; gap: 10px; }
        .brand-icon { width: 12px; height: 12px; background: #00F2FE; border-radius: 50%; box-shadow: 0 0 10px #00F2FE; }
        h1 { font-size: 1.1rem; font-weight: 700; background: linear-gradient(90deg, #00F2FE, #4FACFE); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        
        .badge {
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 600;
            background: rgba(0, 242, 161, 0.15);
            color: #00F2A1;
            border: 1px solid rgba(0, 242, 161, 0.3);
        }
        
        main {
            flex: 1;
            display: flex;
            flex-direction: column;
            gap: 1.2rem;
            padding: 1rem;
            max-width: 1400px;
            margin: 0 auto;
            width: 100%;
        }

        @media (min-width: 900px) {
            main {
                display: grid;
                grid-template-columns: 2fr 1fr;
                padding: 1.5rem;
            }
        }
        
        .card {
            background: #141824;
            border-radius: 16px;
            padding: 1.2rem;
            border: 1px solid rgba(255, 255, 255, 0.08);
            box-shadow: 0 10px 30px rgba(0,0,0,0.4);
        }

        .cam-actions {
            display: flex;
            flex-direction: column;
            gap: 10px;
            margin-bottom: 1rem;
        }

        .btn-cam {
            width: 100%;
            padding: 14px;
            border-radius: 12px;
            font-size: 1rem;
            font-weight: 700;
            border: none;
            cursor: pointer;
            background: linear-gradient(90deg, #00F2FE, #4FACFE);
            color: #0b0e14;
            box-shadow: 0 0 20px rgba(0, 242, 254, 0.3);
            transition: all 0.2s ease;
        }

        .btn-cam.active { background: linear-gradient(90deg, #00F2A1, #00F2FE); }
        
        .video-card {
            background: #141824;
            border-radius: 16px;
            overflow: hidden;
            border: 1px solid rgba(255, 255, 255, 0.08);
            display: flex;
            flex-direction: column;
        }
        
        .video-header {
            padding: 0.8rem 1.2rem;
            background: rgba(255,255,255,0.03);
            font-size: 0.85rem;
            color: #94a3b8;
            border-bottom: 1px solid rgba(255,255,255,0.05);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .video-container {
            position: relative;
            width: 100%;
            background: #000;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 240px;
        }
        
        .video-stream {
            width: 100%;
            height: auto;
            display: block;
            object-fit: contain;
        }

        #localPhoneVideo {
            display: none;
            width: 100%;
            max-height: 240px;
            object-fit: cover;
            border-radius: 8px;
        }
        
        .telemetry-column { display: flex; flex-direction: column; gap: 1rem; }
        
        .card-title {
            font-size: 0.8rem;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: #64748b;
            margin-bottom: 0.8rem;
            font-weight: 600;
        }
        
        .stat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.8rem; }
        
        .stat-box {
            background: rgba(255,255,255,0.03);
            padding: 0.8rem;
            border-radius: 12px;
            border: 1px solid rgba(255,255,255,0.05);
        }
        
        .stat-label { font-size: 0.75rem; color: #94a3b8; margin-bottom: 4px; }
        .stat-value { font-size: 1.3rem; font-weight: 700; color: #00F2FE; }
        
        .progress-bar-bg {
            width: 100%;
            height: 12px;
            background: rgba(255,255,255,0.08);
            border-radius: 6px;
            margin-top: 8px;
            overflow: hidden;
        }
        .progress-bar-fill {
            height: 100%;
            background: linear-gradient(90deg, #00F2FE, #00F2A1);
            width: 50%;
            transition: width 0.2s ease;
        }
        
        .gesture-list { display: flex; flex-direction: column; gap: 8px; }
        .gesture-item {
            padding: 10px 14px;
            background: rgba(0, 242, 254, 0.08);
            border: 1px solid rgba(0, 242, 254, 0.2);
            border-radius: 8px;
            color: #00F2FE;
            font-size: 0.85rem;
            font-weight: 600;
        }

        footer {
            text-align: center;
            padding: 1rem;
            color: #64748b;
            font-size: 0.8rem;
            border-top: 1px solid rgba(255,255,255,0.05);
        }
    </style>
</head>
<body>
    <header>
        <div class="brand">
            <div class="brand-icon"></div>
            <h1>HoloFlux Mobile Gesture Control</h1>
        </div>
        <div class="badge">CLOUDFLARE CANLI</div>
    </header>

    <main>
        <div class="video-card">
            <div class="video-header">
                <span>CANLI KAMERA AKISI (HUD)</span>
                <span id="camSourceBadge" style="color: #00F2FE;">OBS / KAMERA</span>
            </div>
            
            <div class="cam-actions" style="padding: 1rem 1rem 0 1rem;">
                <button id="btnStartPhoneCam" class="btn-cam" onclick="togglePhoneCamera()">
                    📷 TELEFON KAMERASINI BASLAT (IZIN VER)
                </button>
                <video id="localPhoneVideo" autoplay playsinline muted></video>
            </div>

            <div class="video-container">
                <img id="streamImg" class="video-stream" alt="Live Frame">
            </div>
        </div>

        <div class="telemetry-column">
            <div class="card">
                <div class="card-title">SISTEM METRIKLERI</div>
                <div class="stat-grid">
                    <div class="stat-box">
                        <div class="stat-label">CANLI FPS</div>
                        <div class="stat-value" id="val-fps">0.0</div>
                    </div>
                    <div class="stat-box">
                        <div class="stat-label">ALGILANAN EL</div>
                        <div class="stat-value" id="val-hands">0</div>
                    </div>
                </div>
            </div>

            <div class="card">
                <div class="card-title">WINDOWS SES SEVIYESI</div>
                <div class="stat-label">SISTEM SESI %<span id="val-vol-num">50</span></div>
                <div class="progress-bar-bg">
                    <div class="progress-bar-fill" id="val-vol-bar" style="width: 50%;"></div>
                </div>
            </div>

            <div class="card">
                <div class="card-title">AKTIF JESTLER</div>
                <div class="gesture-list" id="val-gestures">
                    <div class="gesture-item" style="color: #94a3b8; background: transparent; border-color: rgba(255,255,255,0.1);">El Algilanmadi</div>
                </div>
            </div>
        </div>
    </main>

    <footer>
        Gesture Control Engine &copy; 2026 - Cloudflare Tunnel Active
    </footer>

    <canvas id="hiddenCanvas" style="display:none;"></canvas>

    <script>
        let phoneCamActive = false;
        let mediaStream = null;
        let sendInterval = null;

        let isFetchingFrame = false;
        function fetchLatestFrame() {
            if (isFetchingFrame) return;
            isFetchingFrame = true;

            fetch('/api/get_frame')
                .then(r => r.json())
                .then(data => {
                    if (data.image) {
                        document.getElementById('streamImg').src = data.image;
                    }
                    isFetchingFrame = false;
                })
                .catch(err => {
                    isFetchingFrame = false;
                });
        }
        setInterval(fetchLatestFrame, 60);

        async function togglePhoneCamera() {
            const btn = document.getElementById('btnStartPhoneCam');
            const videoElem = document.getElementById('localPhoneVideo');

            if (!phoneCamActive) {
                try {
                    mediaStream = await navigator.mediaDevices.getUserMedia({
                        video: {
                            facingMode: 'user',
                            width: { ideal: 640 },
                            height: { ideal: 480 }
                        },
                        audio: false
                    });
                    
                    videoElem.srcObject = mediaStream;
                    videoElem.style.display = 'block';
                    await videoElem.play();
                    
                    phoneCamActive = true;
                    btn.innerText = "🛑 TELEFON KAMERASINI DURDUR";
                    btn.classList.add('active');
                    document.getElementById('camSourceBadge').innerText = "TELEFON KAMERASI (AKTIF)";
                    document.getElementById('camSourceBadge').style.color = "#00F2A1";

                    sendInterval = setInterval(captureAndSendFrame, 70);

                } catch (err) {
                    alert("Kamera İzni Alınamadı!\n" + err.message);
                }
            } else {
                stopPhoneCamera();
            }
        }

        function stopPhoneCamera() {
            const btn = document.getElementById('btnStartPhoneCam');
            const videoElem = document.getElementById('localPhoneVideo');
            
            if (sendInterval) clearInterval(sendInterval);
            if (mediaStream) {
                mediaStream.getTracks().forEach(track => track.stop());
            }
            
            videoElem.style.display = 'none';
            phoneCamActive = false;
            btn.innerText = "📷 TELEFON KAMERASINI BASLAT (IZIN VER)";
            btn.classList.remove('active');
            document.getElementById('camSourceBadge').innerText = "OBS / KAMERA";
            document.getElementById('camSourceBadge').style.color = "#00F2FE";
        }

        function captureAndSendFrame() {
            if (!phoneCamActive) return;
            const videoElem = document.getElementById('localPhoneVideo');
            const canvas = document.getElementById('hiddenCanvas');
            if (videoElem.videoWidth === 0 || videoElem.videoHeight === 0) return;

            canvas.width = 640;
            canvas.height = 480;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(videoElem, 0, 0, canvas.width, canvas.height);

            const dataUrl = canvas.toDataURL('image/jpeg', 0.55);

            fetch('/api/upload_frame', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ image: dataUrl })
            }).catch(err => {});
        }

        function updateTelemetry() {
            fetch('/api/status')
                .then(r => r.json())
                .then(data => {
                    document.getElementById('val-fps').innerText = data.fps.toFixed(1);
                    document.getElementById('val-hands').innerText = data.hands_count;
                    document.getElementById('val-vol-num').innerText = Math.round(data.volume_level);
                    document.getElementById('val-vol-bar').style.width = Math.round(data.volume_level) + '%';
                    
                    const gContainer = document.getElementById('val-gestures');
                    if (!data.active_gestures || data.active_gestures.length === 0) {
                        gContainer.innerHTML = '<div class="gesture-item" style="color: #94a3b8; background: transparent; border-color: rgba(255,255,255,0.1);">El Algilanmadi</div>';
                    } else {
                        gContainer.innerHTML = data.active_gestures.map(g => `<div class="gesture-item">${g}</div>`).join('');
                    }
                })
                .catch(err => {});
        }
        setInterval(updateTelemetry, 350);
    </script>
</body>
</html>
"""

class WebStreamServer:
    def __init__(self, host: str = WEB_HOST, port: int = WEB_PORT):
        self.host = host
        self.port = port
        self.app = Flask(__name__)
        self.current_frame = None
        self.phone_frame = None
        self.has_phone_frame = False
        self.last_phone_frame_time = 0
        self.lock = threading.Lock()
        self.telemetry = {
            "fps": 0.0,
            "hands_count": 0,
            "volume_level": 50,
            "active_gestures": [],
            "status": "RUNNING"
        }
        self.server_thread = None

        self._setup_routes()

    def _setup_routes(self):
        @self.app.route('/')
        def index():
            return render_template_string(HTML_DASHBOARD)

        @self.app.route('/api/get_frame')
        def get_frame():
            with self.lock:
                if self.current_frame is None:
                    return jsonify({"image": None})
                ret, buffer = cv2.imencode('.jpg', self.current_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 65])
                if not ret:
                    return jsonify({"image": None})
                b64_str = base64.b64encode(buffer).decode('utf-8')
                return jsonify({"image": f"data:image/jpeg;base64,{b64_str}"})

        @self.app.route('/api/upload_frame', methods=['POST'])
        def upload_frame():
            try:
                data = request.get_json()
                if not data or 'image' not in data:
                    return jsonify({"error": "No image payload"}), 400

                img_b64 = data['image'].split(',')[1] if ',' in data['image'] else data['image']
                img_bytes = base64.b64decode(img_b64)
                np_arr = np.frombuffer(img_bytes, np.uint8)
                frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

                if frame is not None:
                    with self.lock:
                        self.phone_frame = frame
                        self.has_phone_frame = True
                        self.last_phone_frame_time = time.time()
                    return jsonify({"status": "success"})
            except Exception as e:
                logger.error(f"Error decoding uploaded phone frame: {e}")
                return jsonify({"error": str(e)}), 500

            return jsonify({"error": "Invalid image"}), 400

        @self.app.route('/api/status')
        def api_status():
            return jsonify(self.telemetry)

    def get_latest_phone_frame(self) -> Tuple[bool, np.ndarray]:
        with self.lock:
            if self.has_phone_frame and (time.time() - self.last_phone_frame_time < 3.0):
                return True, self.phone_frame.copy()
            return False, None

    def update_frame_and_telemetry(self, frame: cv2.Mat, fps: float, hands_count: int, volume_level: float, active_gestures: list):
        with self.lock:
            self.current_frame = frame.copy()
            self.telemetry = {
                "fps": fps,
                "hands_count": hands_count,
                "volume_level": volume_level,
                "active_gestures": active_gestures,
                "status": "RUNNING"
            }

    def start(self):
        def run():
            import logging
            log = logging.getLogger('werkzeug')
            log.setLevel(logging.ERROR)
            logger.info(f"Starting Web Dashboard & Phone Ingestion Server on http://localhost:{self.port}")
            self.app.run(host=self.host, port=self.port, debug=False, use_reloader=False, threaded=True)

        self.server_thread = threading.Thread(target=run, daemon=True)
        self.server_thread.start()
