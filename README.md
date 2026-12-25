<div align="center">

<img src="docs/banner.png" alt="HoloFlux Gesture Engine v7.1 Banner" width="100%" />

<br />

[![Version](https://img.shields.io/badge/version-7.1.0_HoloFlux-00f2fe?style=for-the-badge&logo=sparkles&logoColor=04060d)](https://github.com/inandemir/holoflux-gesture-engine)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-21_3D_Landmarks-00f2a1?style=for-the-badge&logo=google&logoColor=04060d)](https://developers.google.com/mediapipe)
[![WebSocket](https://img.shields.io/badge/WebSocket-~18ms_Zero--Drift-a855f7?style=for-the-badge&logo=socketdotio&logoColor=white)](https://flask-sock.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-ff2aa5?style=for-the-badge)](LICENSE)

<h3>
  🖐️ Touchless Computer Vision · 🧊 3D Hologram Particle Morphing · 🎹 Holographic Air Synth · 💻 Full OS & Presentation Control
</h3>

<p>
  <strong>Bilgisayarınızı, 3D hologram parçacıklarını ve havada müzik enstrümanlarını yalnızca el hareketlerinizle kontrol edin.</strong><br />
  <em>Real-time, zero-drift 21-point hand tracking engine built for both Desktop Webcams and Mobile Phones via WebRTC & QR Tunnel.</em>
</p>

[🚀 Quick Start](#-quick-start--kurulum) •
[📸 Screenshots](#-visual-showcase--ekran-görüntüleri) •
[🖐️ 28+ Gestures](#️-gesture--combo-matrix-28-hareket) •
[🏗️ Architecture](#️-zero-drift-system-architecture) •
[⚡ OS & Macros](#-os-presentation--media-automation)

</div>

---

## ✨ What Makes v7.1 (HoloFlux & Air-Synth Edition) Special?

- **🎯 Precision Zero-Drift 21-Point Hand Skeleton (`~18ms` Latency)**
  - **Aspect-Ratio Preserving Vision Pipeline:** Captures and processes 16:9 desktop webcams and 9:16 mobile portrait cameras without ever squashing geometry into 4:3, backed by MediaPipe `model_complexity=1`.
  - **Velocity-Adaptive 1-Euro Stabilizer + 140ms Grace Lock:** Eliminates micro-jitter while stationary, snaps instantaneously (`α → 0.97`) during fast hand motions, and prevents 1-frame flicker drops.
  - **Backpressure-Locked WebSocket Pipeline + Exact `object-fit: cover` Projection:** Prevents frame-queue latency buildup completely and locks landmarks pixel-for-pixel onto every fingertip.
- **❄️ Rock-Solid Time Freeze / Unfreeze Engine**
  - Hold a **Fist (`✊`)** for `320ms` to freeze time with a luminous frost overlay; **any open hand (`>=3` fingers)**, clicking the frost badge, clicking the bottom dock toggle, or pressing **`Space`** immediately resumes time with zero stuck states.
- **🧊 3D Holo-Morph Particle Universe (900+ Particles @ 60 FPS)**
  - Sculpt and rotate 5 parametric 3D holograms directly in mid-air: **Fibonacci Sphere**, **DNA Double Helix**, **Saturn Orbital Rings**, **Quantum Torus**, and **3D Cyber Hypercube**.
- **🎹 Holographic Air Piano & Continuous Virtual Theremin**
  - Play an **8-Key Neon Hologram Piano** (`C4–C5`) or switch to **Virtual Theremin** mode to control continuous frequency (`Hz`) and low-pass synth modulation with a live Web Audio FFT spectrum visualizer.
- **⚡ Dynamic Air-Swipe Trajectory Engine**
  - Sliding-window palm velocity tracking detects crisp **Left, Right, Up, and Down Air-Swipes** to flip scenes, control PowerPoint/Google Slides presentations, or skip Spotify/YouTube tracks.
- **🤖 Zero-Camera 3D Virtual Hand Simulator**
  - No webcam attached? Switch to **`🤖 Virtual Hand`** mode to pilot a synthetic 21-joint 3D hand with your mouse or touchscreen and test every gesture, combo, and scene immediately.
- **📱 Desktop Cockpit + Mobile Responsive (QR & PiP)**
  - Desktop (`>=960px`) renders a dual-panel Command Center with live FPS sparkline, 5-finger telemetry matrix, and macro manager; Mobile (`<960px`) adapts into Split View or **Picture-in-Picture (PiP)** with front/rear camera flip and haptic feedback.
- **🎨 8 AI-Crafted Themes + Polyphonic Web Audio SFX & Ambient Drone**
  - Switch seamlessly across **Cyber Neon**, **Solar Inferno**, **Quantum Biolab**, **Synthwave 84**, **Arctic Zero**, **Blood Moon**, **Hypernova Gold**, and **Void Abyss**, complete with custom procedural sound effects and TR/EN bilingual UI toggle.

---

## 📸 Visual Showcase / Ekran Görüntüleri

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/desktop-holo-morph.png" alt="3D Holo-Morph Saturn Rings" width="100%" />
      <br />
      <b>🧊 3D Holo-Morph (Saturn Rings) &amp; Command Center</b><br />
      <sub>Rotate &amp; morph 900+ 3D particles with live FPS sparkline and 5-finger matrix.</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/desktop-air-synth.png" alt="Holographic Air Synth Piano" width="100%" />
      <br />
      <b>🎹 Holographic Air Piano &amp; Synthwave 84 Theme</b><br />
      <sub>Polyphonic Web Audio synth with 8 touchless neon keys and FFT spectrum visualizer.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/desktop-kamehameha.png" alt="Two-Hand Kamehameha Energy Sphere" width="100%" />
      <br />
      <b>⚡ Two-Hand Kamehameha Core &amp; Quantum Neural Net</b><br />
      <sub>Dual-hand plasma orb scaling in real time inside Quantum Biolab theme.</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/desktop-vfx-shield.png" alt="Hexagonal Energy Shield & Air Drawing" width="100%" />
      <br />
      <b>🛡️ Hexagonal Shield &amp; Neon Air Drawing Studio</b><br />
      <sub>Draw glowing neon strokes in mid-air, summon shields, and export as PNG.</sub>
    </td>
  </tr>
</table>

<div align="center">
  <img src="docs/screenshots/mobile-responsive.png" alt="Mobile Responsive Cockpit View" width="320" />
  <br />
  <b>📱 Mobile Responsive Mode (DNA Double Helix + Virtual Hand / Phone Camera + PiP)</b>
</div>

---

## 🏗️ Zero-Drift System Architecture

```mermaid
flowchart LR
    subgraph Client["Desktop & Mobile Browser (60 FPS)"]
        CAM["WebRTC Cam / PC Cam / Virtual Hand"]
        BP["Backpressure WS Lock"]
        MAP["Aspect-Safe Cover Mapper + Lerp"]
        SCENE["8 Interactive Scenes (3D Holo-Morph & Air Synth)"]
        AUDIO["Polyphonic Web Audio Synth + FFT"]
    end

    subgraph Server["Python Backend (Flask + WebSocket)"]
        MP["MediaPipe Hands (Complexity 1)"]
        STAB["Velocity-Adaptive 1-Euro Stabilizer"]
        MOT["Air-Swipe Trajectory Tracker"]
        CLS["28+ Gesture & Combo Classifier"]
        OS["PyAutoGUI + Pycaw OS Automation"]
    end

    CAM --> BP
    BP -->|"Binary JPEG Stream"| MP
    MP --> STAB
    STAB --> CLS
    STAB --> MOT
    MOT --> OS
    CLS --> OS
    CLS -->|"JSON Landmarks + Events"| MAP
    MAP --> SCENE
    CLS --> AUDIO
```

---

## 🖐️ Gesture & Combo Matrix (28+ Hareket)

### Single-Hand Gestures (Tek El Hareketleri)

| Icon | Gesture | Finger Pattern | Interactive / Visual Effect | OS / Productivity Action |
| :---: | :--- | :--- | :--- | :--- |
| ✋ | **Açık El (Open Palm)** | `[1, 1, 1, 1, 1]` | Unfreeze time, rotate 3D hologram & attract particles | Media Play / Pause (Media Mode) |
| ☝️ | **İşaret (Pointer)** | `[0, 1, 0, 0, 0]` | Play Holographic Air Piano / Theremin cursor | Smooth EMA Mouse Cursor |
| 🤏 | **Sol / Sağ Tık (Click)** | Thumb + Index/Middle | Precision trigger feedback | Left Click / Right Click |
| 🔊 | **Pinch → Ses** | Thumb + Index distance | Real-time volume telemetry | Windows Master Volume (`0%–100%`) |
| ✌️ | **Zafer → Çiz (Peace)** | `[0, 1, 1, 0, 0]` | **Neon Air Drawing Mode** + speed-reactive synth hum | — |
| 🔫 | **Lazer Silah (Plasma)** | `[1, 1, 0, 0, 0]` | Fires glowing plasma bolts with sci-fi laser SFX | — |
| 🕷️ | **Örümcek Ağı (Web)** | `[1, 1, 0, 0, 1]` | Launches radial electric web bursts & synth whip | — |
| 🛡️ | **Kalkan (Shield)** | `[0, 1, 1, 1, 1]` | Summons a rotating dual-ring hexagonal energy shield | — |
| ✊ | **Yumruk (Fist)** | `[0, 0, 0, 0, 0]` | Freezes physics & time (`❄️`) with ice crystal chime | Blank Slide (Presentation Mode) |
| ⏱️ | **Ağır Çekim (Slow-Mo)** | `[0, 0, 0, 0, 1]` | Engages `0.25x` Matrix Bullet-Time physics | — |
| 🤘 | **Rock** | `[0, 1, 0, 0, 1]` | Shockwave + screen shake + **Morph 3D Holo Shape** | Custom Macro (Default: Play/Pause) |
| 👌 | **OK Portal** | Circle + 3 open | Opens spinning dimensional portal & Zoom In (`+`) | Custom Macro (Default: Screenshot) |
| 👎 | **Kara Delik (Black Hole)** | Thumb down | Pulls stars/particles into vortex & Zoom Out (`-`) | — |
| 👍 | **Thumbs Up** | Thumb up | Spawns floating hearts & angelic arpeggio chime | Custom Macro (Default: `Ctrl+C`) |
| 🤙 | **Shaka** | `[1, 0, 0, 0, 1]` | Cycles 8 AI-crafted visual themes & ambient pitch | Custom Macro (Default: `Ctrl+Tab`) |
| 🖖 | **Spock** | Thumb + Ring pinch | Clears the Air Drawing canvas cleanly | — |
| 🤟 | **Üç Parmak (3 Fingers)** | `[0, 1, 1, 1, 0]` | Vertical hand position tracking | Touchless Page Scroll |

### Two-Hand Combos & Dynamic Air-Swipes (İki El & Havada Kaydırma)

| Icon | Motion / Combo | Trigger Condition | Action |
| :---: | :--- | :--- | :--- |
| ⚡ | **Kamehameha Energy Core** | Both open palms facing each other | Generates crackling plasma sphere scaling with hand distance |
| 🫶 | **Two-Hand Heart Nova** | Both index & thumb tips meet | Triggers 20-heart supernova burst + harmonic chime |
| 👏 | **Supernova Clap** | Rapid clap of two palms | Shockwave burst & advance to next scene |
| ✊✊ | **Dual Fist** | Both hands closed together | Switch to previous scene |
| 🤙🤙 | **Double Shaka** | Both hands Shaka | Cycle theme & ambient drone frequency |
| 👈 👉 | **Air-Swipe Left / Right** | Fast horizontal palm flick | Switch Scenes / **Next & Prev Slide** / **Next & Prev Track** |
| 👆 👇 | **Air-Swipe Up / Down** | Fast vertical palm flick | Cycle Theme / **Start Presentation (`F5`)** / Volume Step |

---

## 🎨 8 Interactive 60 FPS Scenes & 8 Themes

| Scene | Description | Supported Interactions |
| :--- | :--- | :--- |
| **🧊 3D Holo-Morph** | 850+ real-time 3D perspective particles morphing between Sphere, DNA Helix, Saturn Rings, Torus & Hypercube | Hand X/Y 3D Rotation, Rock Morph, Black Hole Implosion |
| **🎹 Air Synth** | 8-Key Neon Hologram Piano + Virtual Theremin with live Web Audio FFT spectrum bars | Finger-over-key Polyphonic Synth, Continuous Hz Theremin |
| **🌌 Kozmik Alan** | Interactive starfield with gravitational wells and shooting stars | Gravity pull, Black Hole swirl, Zoom |
| **🧬 Kuantum Ağ** | Dynamic neural network mesh forming glowing electric arcs to all 5 fingertips | 5-finger synaptic lightning, Velocity surge |
| **💻 Matrix Kodu** | Classic digital rain synced to active theme palette | Speed overdrive on gesture events |
| **🔥 Ateş Fırtınası** | Thermal fluid-like ember particles bursting from hand trajectories | Heat bursts, Slow-Mo embers |
| **🌊 Okyanus** | Layered sine-wave ocean generating expanding concentric ripples | Touchless ripple rings |
| **🏙️ Neon Şehir** | Cyber grid with persistent glowing neon trails | Multi-hand light trails |

---

## ⚡ OS, Presentation & Media Automation

All physical OS integrations are **toggleable safely** from the right Command Center sidebar:

- **🖱️ Virtual Mouse (`PyAutoGUI`):** Index finger moves cursor with EMA smoothing; pinch triggers Left/Right click.
- **🔊 System Volume (`Pycaw`):** Smooth Windows Master Volume control mapped to thumb-index pinch distance.
- **📊 Presentation Mode:** Swipe Left/Right in mid-air to navigate PowerPoint / Google Slides / PDF decks hands-free.
- **🎵 Media Controller:** Control Spotify, YouTube, or VLC playback with Air-Swipes without touching your keyboard.
- **⚡ Custom Macro Editor (`⚡ Macros` Modal):** Bind `Thumbs Up`, `Rock`, `OK Portal`, and `Shaka` to `Ctrl+C`, `Ctrl+V`, `Win+Shift+S` (Screenshot), `Mute`, `Ctrl+Tab`, or `Alt+Tab` at runtime.

---

## 🚀 Quick Start / Kurulum

### 1. Clone & Install Dependencies

```bash
git clone https://github.com/inandemir/holoflux-gesture-engine.git
cd holoflux-gesture-engine
pip install -r requirements.txt
```

### 2. Run Locally (Desktop & Wi-Fi)

```bash
python app.py
```

Open **`http://localhost:8009`** in Chrome, Edge, or Safari.  
*(No webcam? Click **`🤖 Sanal El / Virtual Hand`** in the top bar for instant interactive simulation!)*

### 3. Run with Mobile Phone Camera (HTTPS Cloudflare Tunnel + QR)

```bash
python run.py
```

If `cloudflared` is installed on your PATH or in the project directory, `run.py` automatically creates a secure HTTPS tunnel so iOS/Android mobile browsers can grant WebRTC camera access. Click **`📱 QR`** in the top navbar and scan the QR code with your phone!

### 4. Run Unit Tests

```bash
python -m unittest discover -s tests -v
```

---

## 📁 Project Structure

```text
holoflux-gesture-engine/
├── app.py                   # v7.0 Core Engine (WebSocket, MediaPipe, Stabilizer, Swipes, 8 Scenes & UI)
├── run.py                   # Universal Launcher + Automatic Cloudflare HTTPS Tunnel
├── main.py                  # Standalone Desktop OpenCV HUD Window Mode
├── hand_tracker.py          # Modular MediaPipe 21-Point Hand Tracker class
├── gesture_analyzer.py      # 3D Vector Angle & Euclidean Distance Classifier
├── system_controller.py     # EMA Mouse & Pycaw Master Volume Controller
├── hud_visualizer.py        # OpenCV Glassmorphic HUD Renderer
├── web_stream.py            # Legacy MJPEG/REST Streaming Dashboard
├── config.py                # Global Thresholds, Colors & Tuning Constants
├── assets/                  # AI-Generated Theme Textures & Stereo Cyber Ambient WAV Loop
├── docs/
│   ├── banner.png           # Hero Showcase Banner
│   └── screenshots/         # Real Desktop & Mobile Application Screenshots
├── tests/
│   └── test_engine.py       # Unit Tests (Stabilizer, Gestures, Air-Swipes & Flask API)
├── requirements.txt
├── CONTRIBUTING.md
└── LICENSE
```

---

## 🤝 Contributing & License

Contributions, new 3D Holo-Morph shapes, gesture plugins, and cross-platform audio adapters are always welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

Distributed under the **MIT License**. See [LICENSE](LICENSE) for more information.

---

## 🌐 Connect with the Creator / İletişim

<div align="center">

[![Personal Website](https://img.shields.io/badge/Website-inandemir.site-00f2fe?style=for-the-badge&logo=googlechrome&logoColor=04060d)](https://inandemir.site/)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-İnan_Demir-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/inan-demir-117022378/)
[![Medium](https://img.shields.io/badge/Medium-@inandemir-000000?style=for-the-badge&logo=medium&logoColor=white)](https://medium.com/@inandemir)
[![GitHub](https://img.shields.io/badge/GitHub-@inandemir-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/inandemir)

<br />
<sub>Built with ❤️ by <a href="https://inandemir.site/">İnan Demir</a> · Powered by MediaPipe, OpenCV, Flask-Sock & Web Audio API</sub>
</div>
