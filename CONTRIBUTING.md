# Contributing to HoloFlux Gesture Engine

Thank you for your interest in contributing to **HoloFlux Gesture Engine**!

## Development Setup

```bash
git clone https://github.com/inandemir/holoflux-gesture-engine.git
cd holoflux-gesture-engine
pip install -r requirements.txt
python app.py
```

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## Ways to Contribute
- **New 3D Holo-Morph Shapes:** Add parametric 3D equations inside `holoMorph.targetFor()` in `app.py`.
- **New Gesture Recognizers:** Extend `recognize()` and `two_hand_event()` with normalized landmark ratios.
- **Cross-Platform Audio Drivers:** Add macOS (`osascript`) or Linux (`pactl`/`amixer`) volume backends alongside Windows Pycaw.
- **Audio & Visual Themes:** Contribute Web Audio synth patches or dark atmospheric background textures in `assets/`.

## Pull Request Checklist
1. Ensure `python -m unittest discover -s tests -v` passes with zero errors.
2. Keep the UI responsive across both Desktop (`>=960px`) and Mobile (`<960px`) viewports.
3. Update `README.md` if you add new gestures, scenes, or API endpoints.
