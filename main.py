import os
import re

import cv2
import numpy as np
from cvzone.HandTrackingModule import HandDetector


# Application settings
WIDTH, HEIGHT = 1280, 720
SLIDES_FOLDER = "presentation"
CAMERA_PREVIEW_HEIGHT, CAMERA_PREVIEW_WIDTH = 120, 213
GESTURE_THRESHOLD = 300
BUTTON_DELAY = 10


def get_slide_paths(folder_path):
    """Return slide image files in natural numerical order."""
    supported_extensions = (".png", ".jpg", ".jpeg")
    image_names = [
        name
        for name in os.listdir(folder_path)
        if name.lower().endswith(supported_extensions)
    ]
    return sorted(
        image_names,
        key=lambda name: [
            int(part) if part.isdigit() else part.lower()
            for part in re.split(r"(\d+)", name)
        ],
    )


if not os.path.isdir(SLIDES_FOLDER):
    raise SystemExit(f"Error: The '{SLIDES_FOLDER}' folder was not found.")

path_images = get_slide_paths(SLIDES_FOLDER)
if not path_images:
    raise SystemExit(f"Error: No PNG or JPG slide images found in '{SLIDES_FOLDER}'.")

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise SystemExit(
        "Error: Camera could not be opened. Check camera permissions or close other camera apps."
    )

cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)

detector = HandDetector(detectionCon=0.8, maxHands=1)

slide_number = 0
button_pressed = False
button_counter = 0
annotations = []
current_stroke = None
last_draw_point = None

try:
    while True:
        success, img = cap.read()
        if not success:
            print("Error: Could not read from the camera.")
            break

        img = cv2.flip(img, 1)
        slide_path = os.path.join(SLIDES_FOLDER, path_images[slide_number])
        img_current = cv2.imread(slide_path)

        if img_current is None:
            print(f"Error: Could not load slide '{slide_path}'.")
            break

        slide_height, slide_width, _ = img_current.shape
        camera_height, camera_width, _ = img.shape
        hands, img = detector.findHands(img)
        cv2.line(img, (0, GESTURE_THRESHOLD), (camera_width, GESTURE_THRESHOLD), (0, 255, 0), 4)

        if hands and not button_pressed:
            hand = hands[0]
            fingers = detector.fingersUp(hand)
            _, center_y = hand["center"]
            landmarks = hand["lmList"]

            # Map the index fingertip from the camera image to the slide image.
            finger_x = int(np.interp(landmarks[8][0], [0, camera_width], [0, slide_width - 1]))
            finger_y = int(np.interp(landmarks[8][1], [0, camera_height], [0, slide_height - 1]))
            index_finger = (
                max(0, min(finger_x, slide_width - 1)),
                max(0, min(finger_y, slide_height - 1)),
            )

            # Navigation gestures work only above the green line.
            if center_y <= GESTURE_THRESHOLD:
                if fingers == [1, 0, 0, 0, 0] and slide_number > 0:
                    slide_number -= 1
                    annotations = []
                    button_pressed = True
                elif fingers == [0, 0, 0, 0, 1] and slide_number < len(path_images) - 1:
                    slide_number += 1
                    annotations = []
                    button_pressed = True

                current_stroke = None
                last_draw_point = None

            # Pointer: index and middle fingers.
            if fingers == [0, 1, 1, 0, 0]:
                cv2.circle(img_current, index_finger, 12, (0, 0, 255), cv2.FILLED)
                current_stroke = None
                last_draw_point = None

            # Draw: index finger only, with smoothing to reduce jitter.
            elif fingers == [0, 1, 0, 0, 0]:
                if current_stroke is None:
                    current_stroke = []
                    annotations.append(current_stroke)
                    last_draw_point = index_finger
                else:
                    last_draw_point = (
                        int(last_draw_point[0] * 0.7 + index_finger[0] * 0.3),
                        int(last_draw_point[1] * 0.7 + index_finger[1] * 0.3),
                    )

                current_stroke.append(last_draw_point)
                cv2.circle(img_current, last_draw_point, 12, (0, 0, 255), cv2.FILLED)

            # Erase: index, middle, and ring fingers.
            elif fingers == [0, 1, 1, 1, 0]:
                if annotations:
                    annotations.pop()
                    button_pressed = True
                current_stroke = None
                last_draw_point = None

            else:
                current_stroke = None
                last_draw_point = None
        else:
            current_stroke = None
            last_draw_point = None

        if button_pressed:
            button_counter += 1
            if button_counter > BUTTON_DELAY:
                button_counter = 0
                button_pressed = False

        for stroke in annotations:
            for point_number in range(1, len(stroke)):
                cv2.line(img_current, stroke[point_number - 1], stroke[point_number], (0, 0, 200), 12)

        camera_preview = cv2.resize(img, (CAMERA_PREVIEW_WIDTH, CAMERA_PREVIEW_HEIGHT))
        img_current[0:CAMERA_PREVIEW_HEIGHT, slide_width - CAMERA_PREVIEW_WIDTH:slide_width] = camera_preview

        cv2.imshow("Camera", img)
        cv2.imshow("Slides", img_current)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
finally:
    cap.release()
    cv2.destroyAllWindows()
