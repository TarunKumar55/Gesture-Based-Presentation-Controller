# Gesture-Based Web & PowerPoint Controller

Control a focused web browser or a locally running Microsoft PowerPoint slideshow with webcam-based hand gestures. The project uses MediaPipe hand tracking, OpenCV, and PyAutoGUI—no file upload is required.

## Features

- Launcher to choose Web Control or PowerPoint Control
- Real PowerPoint slideshow navigation with hand gestures
- Browser back/forward navigation and fast scrolling
- Smooth relative mouse control and pinch-to-click
- Always-on-top webcam popup with detected gesture, finger pattern, and FPS
- Console output for each newly detected command
- Low-latency camera configuration and stabilized hand tracking

## Requirements

- Windows
- Python 3.13 or later
- Webcam
- Microsoft PowerPoint for PowerPoint control

## Installation

Open PowerShell in the project folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Start the application

```powershell
.\.venv\Scripts\python.exe app.py
```

Choose **Control PowerPoint Slides** or **Control Web Browser**.

## PowerPoint control

1. Open your `.ppt` or `.pptx` file locally in Microsoft PowerPoint.
2. Press `F5` to start Slide Show.
3. Start this application and choose **Control PowerPoint Slides**.
4. Click the PowerPoint slideshow window once to keep it focused.
5. Use gestures above the green line in the webcam popup.

| Gesture | Action |
| --- | --- |
| Index + middle fingers | Next slide |
| Index + middle + ring fingers | Previous slide |

## Web control

1. Start the application and choose **Control Web Browser**.
2. Click the browser tab you want to control. The camera popup remains visible on top.
3. Use browser commands above the green line and cursor control anywhere in the camera frame.

| Gesture | Action |
| --- | --- |
| Index + middle fingers | Browser back |
| Index + middle + ring fingers | Browser forward |
| Closed fist | Scroll up |
| Open palm | Scroll down |
| Index finger only | Move mouse cursor |
| Bring thumb and index fingertip together, then release | Click |

The console prints detected commands, for example `Detected: Browser: Back` and `Detected: Pointer mode`. Repeated identical frames are not printed repeatedly.

## Safety and usage notes

- Press `q` while the controller popup is selected to exit it.
- Moving the mouse to a screen corner activates a safety pause; move the physical mouse away from the corner before continuing.
- For the best tracking, keep your full hand visible with the palm facing the camera and use good front lighting.

## Project structure

```text
app.py              Controller selection screen
ppt_controller.py   Real PowerPoint slideshow controller
web_controller.py   Browser-control application
hand_tracker.py     Stable MediaPipe hand-tracking wrapper
requirements.txt    Python dependencies
```
