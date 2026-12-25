"""
HoloFlux Gesture Engine v7.1 — Universal Launcher
Starts the Flask/WebSocket HoloFlux & Air-Synth Gesture Engine and automatically
initializes a Cloudflare HTTPS Tunnel (if cloudflared is available) for mobile WebRTC.
"""

import subprocess
import threading
import sys
import os
import time
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TUNNEL_FILE = os.path.join(BASE_DIR, ".tunnel_url.txt")

def find_cloudflared():
    candidates = [
        os.path.join(BASE_DIR, "cloudflared.exe"),
        os.path.join(os.path.expanduser("~"), "Desktop", "cloudflared.exe"),
        "cloudflared.exe",
        "cloudflared",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    try:
        result = subprocess.run(["where", "cloudflared"], capture_output=True, text=True)
        if result.returncode == 0:
            return result.stdout.strip().split("\n")[0].strip()
    except Exception:
        pass
    return None

def start_tunnel(cf_path: str, port: int = 8009):
    if os.path.exists(TUNNEL_FILE):
        try:
            os.remove(TUNNEL_FILE)
        except Exception:
            pass

    print(f"\n[TUNNEL] Cloudflare HTTPS Tüneli başlatılıyor: {cf_path}")
    proc = subprocess.Popen(
        [cf_path, "tunnel", "--url", f"http://localhost:{port}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )
    url_found = threading.Event()

    def reader():
        for line in proc.stdout:
            line = line.strip()
            match = re.search(r"https://[a-z0-9\-]+\.trycloudflare\.com", line)
            if match and not url_found.is_set():
                url = match.group(0)
                try:
                    with open(TUNNEL_FILE, "w", encoding="utf-8") as f:
                        f.write(url)
                except Exception:
                    pass
                print("\n" + "═" * 64)
                print("  📱 TELEFON VEYA TABLETTEN BAĞLANMAK İÇİN HTTPS LİNKİ:")
                print(f"  👉 {url}")
                print("  (Ayrıca üst bardaki '📱 QR' butonundan QR kod okutabilirsiniz)")
                print("═" * 64 + "\n")
                url_found.set()

    t = threading.Thread(target=reader, daemon=True)
    t.start()
    return proc

if __name__ == "__main__":
    print("""
╔════════════════════════════════════════════════════════════════╗
║    HOLOFLUX GESTURE ENGINE v7.1 — ZERO-DRIFT & AIR-SYNTH ED.   ║
╚════════════════════════════════════════════════════════════════╝
""")
    cf = find_cloudflared()
    tunnel_proc = None
    if cf:
        tunnel_proc = start_tunnel(cf, port=8009)
        time.sleep(3)
    else:
        print("[LAUNCHER] cloudflared.exe bulunamadı — yerel ağ modunda başlatılıyor (http://localhost:8009)")

    try:
        import app as gesture_app
        gesture_app.run_server()
    except KeyboardInterrupt:
        print("\n[LAUNCHER] Kapatılıyor...")
    finally:
        if os.path.exists(TUNNEL_FILE):
            try:
                os.remove(TUNNEL_FILE)
            except Exception:
                pass
        if tunnel_proc:
            tunnel_proc.terminate()
        print("[LAUNCHER] Sistem güvenli şekilde kapatıldı.")
