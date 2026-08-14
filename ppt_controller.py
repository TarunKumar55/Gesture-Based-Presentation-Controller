"""Control a locally running PowerPoint slideshow with hand gestures."""

import time

import cv2
import pyautogui

from hand_tracker import HandDetector


WIDTH, HEIGHT = 1280, 720
COMMAND_ZONE_HEIGHT = 420
ACTION_COOLDOWN = 0.7
PREVIEW_WIDTH, PREVIEW_HEIGHT = 480, 270

pyautogui.PAUSE = 0.02
pyautogui.FAILSAFE = True

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
if not cap.isOpened():
    raise SystemExit("Error: Camera could not be opened. Close other camera apps and try again.")

cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))

screen_width, _ = pyautogui.size()
detector = HandDetector(detectionCon=0.6, maxHands=1)
last_action_time = 0.0
last_reported_command = None

cv2.namedWindow("PowerPoint Gesture Controller", cv2.WINDOW_NORMAL)
cv2.resizeWindow("PowerPoint Gesture Controller", PREVIEW_WIDTH, PREVIEW_HEIGHT)
cv2.moveWindow("PowerPoint Gesture Controller", screen_width - PREVIEW_WIDTH - 30, 40)
cv2.setWindowProperty("PowerPoint Gesture Controller", cv2.WND_PROP_TOPMOST, 1)

print("Open and focus a PowerPoint slideshow. Press q in this popup to quit.")

try:
    while True:
        success, img = cap.read()
        if not success:
            print("Error: Could not read from the camera.")
            break

        img = cv2.flip(img, 1)
        _, camera_width, _ = img.shape
        hands, img = detector.findHands(img)
        command_label = "Focus PowerPoint, then gesture"
        finger_pattern_label = "Fingers: -"
        cv2.line(img, (0, COMMAND_ZONE_HEIGHT), (camera_width, COMMAND_ZONE_HEIGHT), (0, 255, 0), 4)

        if hands:
            hand = hands[0]
            fingers = detector.fingersUp(hand)
            _, center_y = hand["center"]
            now = time.monotonic()
            finger_pattern_label = "Fingers (T I M R L): " + " ".join(map(str, fingers))

            if center_y <= COMMAND_ZONE_HEIGHT:
                # Two and three raised fingers are much more reliable than
                # thumb/little-finger gestures at different distances.
                if fingers == [0, 1, 1, 0, 0]:
                    command_label = "Next slide"
                    if now - last_action_time >= ACTION_COOLDOWN:
                        pyautogui.press("right")
                        last_action_time = now
                elif fingers == [0, 1, 1, 1, 0]:
                    command_label = "Previous slide"
                    if now - last_action_time >= ACTION_COOLDOWN:
                        pyautogui.press("left")
                        last_action_time = now
                else:
                    command_label = "2 fingers: next | 3 fingers: previous"
            else:
                command_label = "Raise hand above green line"

        if command_label != "Focus PowerPoint, then gesture" and command_label != last_reported_command:
            print(f"Detected: {command_label}")
        last_reported_command = command_label

        cv2.rectangle(img, (12, 12), (570, 78), (20, 20, 20), cv2.FILLED)
        cv2.putText(img, command_label, (25, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        cv2.putText(img, finger_pattern_label, (20, 125), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
        cv2.putText(img, "PowerPoint commands above green line", (20, COMMAND_ZONE_HEIGHT - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 0), 2)
        cv2.putText(img, "q: quit", (20, 690), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2)
        cv2.imshow("PowerPoint Gesture Controller", img)
        cv2.setWindowProperty("PowerPoint Gesture Controller", cv2.WND_PROP_TOPMOST, 1)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
finally:
    cap.release()
    detector.close()
    cv2.destroyAllWindows()
