# CyperVision

A real-time ASCII video renderer built with Python.

CyperVision transforms ordinary video frames into character-based visuals, creating an animated ASCII representation of the original video.

## Features

- Import and play local video files.
- Real-time ASCII video rendering.
- Customizable character density.
- Multiple text colour schemes.
- Play, pause and restart controls.
- Fullscreen Cinema Mode.
- Black background with customizable ASCII characters.

## Technology Stack

- Python
- OpenCV
- NumPy
- PySide6
- Qt

## Requirements

- Python 3.10+
- Linux desktop environment
- pip

## Installation

Clone the repository:

```bash
git clone https://github.com/CyperSonic/CyperVision.git
cd CyperVision
```

Create a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run the Application

```bash
python -m src.main
```

## Controls

| Control | Function |
|---|---|
| Open Video | Import a video |
| Play / Pause | Control playback |
| Restart | Restart the video |
| Colour Selector | Change character colour |
| Density Slider | Adjust character density |
| F11 | Toggle Cinema Mode |
| Esc | Exit Cinema Mode |

## Project Structure

```text
CyperVision/
├── assets/
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── ui.py
│   ├── ascii_renderer.py
│   └── video_processor.py
├── tests/
├── requirements.txt
├── .gitignore
└── README.md
```

## Project Status

Currently under active development.

## Author

CyperSonic

GitHub: https://github.com/CyperSonic

---

