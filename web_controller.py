import time
from collections import deque

import cv2
import numpy as np
import pyautogui
from hand_tracker import HandDetector


# Camera and gesture settings
WIDTH, HEIGHT = 1280, 720
COMMAND_ZONE_HEIGHT = 420
ACTION_COOLDOWN = 0.6
SCROLL_AMOUNT = 10
SCROLL_COOLDOWN = 0.12
PINCH_RATIO = 0.35
POINTER_SPEED = 4.0
DETECTION_CONFIDENCE = 0.50
POINTER_SMOOTHING = 0.25
POINTER_DEAD_ZONE = 3
POINTER_GRACE_PERIOD = 1.5
POINTER_HISTORY_SIZE = 5
PREVIEW_WIDTH, PREVIEW_HEIGHT = 480, 270

pyautogui.PAUSE = 0.02
pyautogui.FAILSAFE = True  # Move the mouse to a screen corner for an emergency stop.


def limited_value(value, minimum, maximum):
    return max(minimum, min(value, maximum))


cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
if not cap.isOpened():
    raise SystemExit(
        "Error: Camera could not be opened. Check camera permissions or close other camera apps."
    )

cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
# Keep only the newest frame to reduce camera lag. MJPG is widely supported
# by USB webcams and reduces the cost of transferring 720p frames.
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))

screen_width, screen_height = pyautogui.size()
detector = HandDetector(detectionCon=DETECTION_CONFIDENCE, maxHands=1)
last_action_time = 0.0
last_scroll_time = 0.0
last_reported_command = None
pinch_was_active = False
pointer_is_active = False
smoothed_hand_position = None
previous_pointer_hand_position = None
last_pointer_seen_time = 0.0
pointer_history = deque(maxlen=POINTER_HISTORY_SIZE)
previous_frame_time = time.monotonic()

# Keep a compact webcam preview visible while the browser remains focused.
cv2.namedWindow("Web Gesture Controller", cv2.WINDOW_NORMAL)
cv2.resizeWindow("Web Gesture Controller", PREVIEW_WIDTH, PREVIEW_HEIGHT)
cv2.moveWindow("Web Gesture Controller", screen_width - PREVIEW_WIDTH - 30, 40)
cv2.setWindowProperty("Web Gesture Controller", cv2.WND_PROP_TOPMOST, 1)

try:
    while True:
        success, img = cap.read()
        if not success:
            print("Error: Could not read from the camera.")
            break

        img = cv2.flip(img, 1)
        camera_height, camera_width, _ = img.shape
        current_frame_time = time.monotonic()
        fps = 1 / max(current_frame_time - previous_frame_time, 0.001)
        previous_frame_time = current_frame_time
        hands, img = detector.findHands(img)
        command_label = "Waiting for gesture"
        finger_pattern_label = "Fingers: -"
        cv2.line(img, (0, COMMAND_ZONE_HEIGHT), (camera_width, COMMAND_ZONE_HEIGHT), (0, 255, 0), 4)

        if hands:
            hand = hands[0]
            fingers = detector.fingersUp(hand)
            landmarks = hand["lmList"]
            _, center_y = hand["center"]
            now = time.monotonic()
            action_ready = now - last_action_time >= ACTION_COOLDOWN
            scroll_ready = now - last_scroll_time >= SCROLL_COOLDOWN
            raised_finger_count = sum(fingers)
            finger_pattern_label = "Fingers (T I M R L): " + " ".join(map(str, fingers))

            # Show the recognized command continuously, even during the
            # cooldown between actions.
            if center_y <= COMMAND_ZONE_HEIGHT:
                if fingers == [0, 1, 1, 0, 0]:
                    command_label = "Browser: Back"
                elif fingers == [0, 1, 1, 1, 0]:
                    command_label = "Browser: Forward"
                elif raised_finger_count == 0:
                    command_label = "Browser: Scroll up"
                elif raised_finger_count >= 4:
                    command_label = "Browser: Scroll down"

            # Browser commands work only above the green line. Navigation has
            # a longer delay; scrolling is intentionally more frequent.
            if center_y <= COMMAND_ZONE_HEIGHT:
                if fingers == [0, 1, 1, 0, 0] and action_ready:
                    command_label = "Browser: Back"
                    pyautogui.hotkey("alt", "left")
                    last_action_time = now
                    cv2.putText(img, "Back", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                elif fingers == [0, 1, 1, 1, 0] and action_ready:
                    command_label = "Browser: Forward"
                    pyautogui.hotkey("alt", "right")
                    last_action_time = now
                    cv2.putText(img, "Forward", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                # A closed fist scrolls up. An open hand scrolls down; the
                # thumb may not always be recognised, so count raised fingers.
                elif raised_finger_count == 0 and scroll_ready:
                    command_label = "Browser: Scroll up"
                    pyautogui.scroll(SCROLL_AMOUNT)
                    last_scroll_time = now
                    cv2.putText(img, "Scroll up", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                elif raised_finger_count >= 4 and scroll_ready:
                    command_label = "Browser: Scroll down"
                    pyautogui.scroll(-SCROLL_AMOUNT)
                    last_scroll_time = now
                    cv2.putText(img, "Scroll down", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            # Index-only (or thumb + index for a pinch) controls the pointer
            # anywhere in the frame. This keeps most of the camera usable even
            # when the command zone is large.
            pointer_gesture = fingers in ([0, 1, 0, 0, 0], [1, 1, 0, 0, 0])
            if pointer_gesture:
                if command_label == "Waiting for gesture":
                    command_label = "Pointer mode"
                hand_position = (landmarks[8][0], landmarks[8][1])

                # Relative velocity control has no fixed movement area: each
                # fingertip movement shifts the cursor from its current place.
                if not pointer_is_active:
                    pointer_is_active = True
                    smoothed_hand_position = hand_position
                    previous_pointer_hand_position = hand_position
                    pointer_history.clear()
                    pointer_history.append(hand_position)
                else:
                    # Median filtering rejects single-frame landmark spikes;
                    # exponential smoothing then removes remaining micro-jitter.
                    pointer_history.append(hand_position)
                    filtered_hand_position = (
                        float(np.median([point[0] for point in pointer_history])),
                        float(np.median([point[1] for point in pointer_history])),
                    )
                    hand_delta_x = filtered_hand_position[0] - smoothed_hand_position[0]
                    hand_delta_y = filtered_hand_position[1] - smoothed_hand_position[1]
                    # Ignore tiny landmark fluctuations before smoothing.
                    if abs(hand_delta_x) >= POINTER_DEAD_ZONE:
                        smoothed_hand_position = (
                            smoothed_hand_position[0] + hand_delta_x * POINTER_SMOOTHING,
                            smoothed_hand_position[1],
                        )
                    if abs(hand_delta_y) >= POINTER_DEAD_ZONE:
                        smoothed_hand_position = (
                            smoothed_hand_position[0],
                            smoothed_hand_position[1] + hand_delta_y * POINTER_SMOOTHING,
                        )

                movement_x = (smoothed_hand_position[0] - previous_pointer_hand_position[0]) * POINTER_SPEED
                movement_y = (smoothed_hand_position[1] - previous_pointer_hand_position[1]) * POINTER_SPEED
                mouse_action_allowed = True
                if movement_x or movement_y:
                    try:
                        pyautogui.moveRel(movement_x, movement_y, duration=0)
                    except pyautogui.FailSafeException:
                        # Reaching a screen corner is PyAutoGUI's emergency
                        # stop. Keep the app alive, but wait for the user to
                        # move the physical mouse away before resuming.
                        command_label = "Safety pause: move mouse away from corner"
                        pointer_is_active = False
                        pointer_history.clear()
                        mouse_action_allowed = False
                previous_pointer_hand_position = smoothed_hand_position
                last_pointer_seen_time = now

                thumb_index_distance = np.hypot(
                    landmarks[8][0] - landmarks[4][0], landmarks[8][1] - landmarks[4][1]
                )
                palm_width = np.hypot(
                    landmarks[17][0] - landmarks[5][0], landmarks[17][1] - landmarks[5][1]
                )
                pinch_is_active = thumb_index_distance < palm_width * PINCH_RATIO

                # Click only when a new pinch begins. Keeping fingers pinched
                # will not create repeated clicks.
                if pinch_is_active and not pinch_was_active and action_ready and mouse_action_allowed:
                    try:
                        pyautogui.click()
                        last_action_time = now
                        command_label = "Click"
                        cv2.putText(img, "Click", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    except pyautogui.FailSafeException:
                        command_label = "Safety pause: move mouse away from corner"
                        pointer_is_active = False
                        pointer_history.clear()

                pinch_was_active = pinch_is_active
            else:
                pinch_was_active = False
        else:
            pinch_was_active = False

        # Keep the pointer connected through short hand-tracking dropouts.
        # It disconnects only after the hand has been absent for a moment.
        if pointer_is_active and time.monotonic() - last_pointer_seen_time > POINTER_GRACE_PERIOD:
            pointer_is_active = False
            smoothed_hand_position = None
            previous_pointer_hand_position = None
            pointer_history.clear()

        # Print every newly recognized gesture/mode once. Repeating the same
        # pose across many camera frames does not flood the console.
        if command_label != "Waiting for gesture" and command_label != last_reported_command:
            print(f"Detected: {command_label}")
        last_reported_command = command_label

        cv2.putText(img, "Command zone", (20, COMMAND_ZONE_HEIGHT - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.rectangle(img, (12, 12), (500, 78), (20, 20, 20), cv2.FILLED)
        cv2.putText(img, command_label, (25, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
        cv2.putText(img, finger_pattern_label, (20, 125), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
        cv2.putText(img, f"FPS: {fps:.0f}", (20, 95), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(img, "q: quit", (20, camera_height - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.imshow("Web Gesture Controller", img)
        cv2.setWindowProperty("Web Gesture Controller", cv2.WND_PROP_TOPMOST, 1)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
finally:
    cap.release()
    detector.close()
    cv2.destroyAllWindows()
