# Gesture-Based Presentation Controller

A Python application that uses a webcam and hand gestures to control image-based presentation slides. Navigate between slides, use a pointer, draw annotations, and erase the latest drawing.

## Features

- Webcam-based hand tracking with MediaPipe and CVZone
- Previous and next slide navigation
- Pointer mode
- Smoothed drawing annotations
- Erase the latest drawing

## Requirements

- Windows
- Python 3.13 or later
- Webcam

## Installation

Open PowerShell in the project folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run the project

```powershell
.\.venv\Scripts\python.exe main.py
```

Allow camera access if Windows asks. Press `q` while an application window is selected to exit.

## Gesture controls

Keep your hand above the green horizontal line to change slides.

| Gesture | Action |
| --- | --- |
| Thumb only | Previous slide |
| Little finger only | Next slide |
| Index + middle fingers | Pointer |
| Index finger only | Draw |
| Index + middle + ring fingers | Erase the latest drawing |

## Slides

Place PNG or JPG slide images in the `presentation` folder. The application loads them in natural numerical order, for example `1.png`, `2.png`, `10.png`.

## Project structure

```text
main.py             Main application
presentation/       Slide images
requirements.txt    Python dependencies
```
