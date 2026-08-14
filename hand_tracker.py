"""Stable MediaPipe hand-tracking wrapper used by both controllers."""

import os
import time
import urllib.request
from pathlib import Path

# Configure native MediaPipe/TensorFlow logging before importing the libraries.
# Controllers print their own detected commands, keeping the console readable.
os.environ.setdefault("GLOG_minloglevel", "3")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

# MediaPipe writes informational native-runtime diagnostics directly to stderr.
# This is an end-user gesture controller, so keep that stream quiet and reserve
# the console for the commands recognized by the application.
if os.environ.get("GESTURE_SHOW_NATIVE_LOGS") != "1":
    _native_log_sink = os.open(os.devnull, os.O_WRONLY)
    os.dup2(_native_log_sink, 2)

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)
MODEL_PATH = Path(__file__).with_name("hand_landmarker.task")


class HandDetector:
    """Return CVZone-compatible hand data using MediaPipe's video tracker."""

    def __init__(self, detectionCon=0.6, maxHands=1, minTrackCon=0.6):
        if not MODEL_PATH.exists():
            print("Downloading the MediaPipe hand model (one-time setup)...")
            urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)

        options = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(MODEL_PATH)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=maxHands,
            min_hand_detection_confidence=detectionCon,
            min_hand_presence_confidence=minTrackCon,
            min_tracking_confidence=minTrackCon,
        )
        self.detector = vision.HandLandmarker.create_from_options(options)
        self.last_timestamp = 0

    def findHands(self, img):
        """Detect hands while providing MediaPipe a strictly increasing timestamp."""
        timestamp = max(int(time.monotonic() * 1000), self.last_timestamp + 1)
        self.last_timestamp = timestamp

        rgb_image = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_image)
        result = self.detector.detect_for_video(mp_image, timestamp)

        all_hands = []
        height, width, _ = img.shape
        for hand_number, landmarks in enumerate(result.hand_landmarks):
            lm_list = []
            x_values = []
            y_values = []
            for landmark in landmarks:
                x = int(landmark.x * width)
                y = int(landmark.y * height)
                lm_list.append([x, y, 0])
                x_values.append(x)
                y_values.append(y)

            xmin, xmax = min(x_values), max(x_values)
            ymin, ymax = min(y_values), max(y_values)
            box_width, box_height = xmax - xmin, ymax - ymin

            hand_type = "Unknown"
            if hand_number < len(result.handedness) and result.handedness[hand_number]:
                hand_type = result.handedness[hand_number][0].category_name

            all_hands.append(
                {
                    "lmList": lm_list,
                    "bbox": (xmin, ymin, box_width, box_height),
                    "center": (xmin + box_width // 2, ymin + box_height // 2),
                    "type": hand_type,
                }
            )
            cv2.rectangle(img, (xmin - 15, ymin - 15), (xmax + 15, ymax + 15), (255, 0, 255), 2)

        return all_hands, img

    @staticmethod
    def fingersUp(hand):
        """Return [thumb, index, middle, ring, little] raised states."""
        landmarks = hand["lmList"]
        hand_type = hand["type"]

        if hand_type == "Left":
            thumb_up = landmarks[4][0] < landmarks[3][0]
        else:
            thumb_up = landmarks[4][0] > landmarks[3][0]

        fingers = [int(thumb_up)]
        for tip_index in (8, 12, 16, 20):
            fingers.append(int(landmarks[tip_index][1] < landmarks[tip_index - 2][1]))
        return fingers

    def close(self):
        self.detector.close()
