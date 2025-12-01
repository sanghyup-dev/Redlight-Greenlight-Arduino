import os
import time
import urllib.request

import cv2
import numpy as np
import serial

from mediapipe import Image, ImageFormat
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

# ===================== 설정값 =====================

SERIAL_PORT = "COM5"
BAUDRATE = 9600

LANDMARKER_MODEL_PATH = "hand_landmarker.task"
LANDMARKER_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)

DETECT_EVERY_N = 3      # 3프레임마다 ROI 재탐색
MOTION_THRESH = 80      # diff threshold
AREA_MIN = 10           # 너무 작은 contour는 노이즈로 무시
BLUR_SIZE = (5, 5)
WAIT_MS = 40            # ESC 체크 주기


# ===================== 유틸: 모델 로드 =====================

def ensure_hand_landmarker_model(path: str) -> str | None:
    """모델 파일이 없으면 다운로드를 시도하고, 최종 경로나 None을 반환."""
    if os.path.exists(path):
        return path

    try:
        print(f"[info] downloading hand landmarker model to {path}")
        urllib.request.urlretrieve(LANDMARKER_MODEL_URL, path)
        print("[info] download complete")
        return path
    except Exception as exc:
        print(f"[warn] failed to download model: {exc}")
        return None


def load_hand_landmarker(model_path: str):
    """MediaPipe HandLandmarker 초기화 (실패하면 None)."""
    model_path = ensure_hand_landmarker_model(model_path)
    if model_path is None:
        return None

    base_options = mp_python.BaseOptions(model_asset_path=model_path)
    options = mp_vision.HandLandmarkerOptions(
        base_options=base_options,
        running_mode=mp_vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.4,
        min_hand_presence_confidence=0.4,
        min_tracking_confidence=0.4,
    )
    try:
        landmarker = mp_vision.HandLandmarker.create_from_options(options)
        print("[info] hand landmarker ready")
        return landmarker
    except Exception as exc:
        print(f"[warn] failed to init hand landmarker: {exc}")
        return None


# ============================================================
# 1. ROI 구하는 함수
# ============================================================

def get_roi_box(
    frame: np.ndarray,
    landmarker,
    frame_idx: int,
    last_roi_box: tuple[int, int, int, int] | None,
    detect_every_n: int = DETECT_EVERY_N,
) -> tuple[int, int, int, int]:
    h, w = frame.shape[:2]

    if landmarker is None:
        return (0, 0, w, h)

    if frame_idx % detect_every_n != 0 and last_roi_box is not None:
        return last_roi_box

    timestamp_ms = int(time.time() * 1000)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = Image(image_format=ImageFormat.SRGB, data=rgb)

    try:
        result = landmarker.detect_for_video(mp_image, timestamp_ms)
    except Exception as exc:
        print(f"[warn] landmarker failed: {exc}")
        return (0, 0, w, h)

    if not result.hand_landmarks:
        return (0, 0, w, h)

    xs = [lm.x * w for lm in result.hand_landmarks[0]]
    ys = [lm.y * h for lm in result.hand_landmarks[0]]

    pad = 20
    x1 = max(0, int(min(xs) - pad))
    y1 = max(0, int(min(ys) - pad))
    x2 = min(w, int(max(xs) + pad))
    y2 = min(h, int(max(ys) + pad))

    if x2 <= x1 or y2 <= y1:
        return (0, 0, w, h)

    return (x1, y1, x2, y2)


# ============================================================
# 2. ROI 영역을 잘라내고 정제해서 이미지를 돌려주는 함수
# ============================================================

def extract_and_preprocess_roi(
    frame: np.ndarray,
    roi_box: tuple[int, int, int, int],
) -> np.ndarray | None:

    x1, y1, x2, y2 = roi_box
    roi = frame[y1:y2, x1:x2]

    if roi.size == 0:
        return None

    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, BLUR_SIZE, 0)
    return blur


# ============================================================
# 3. 두 이미지를 비교해서 contour(모션 박스)를 반환하는 함수
# ============================================================

def detect_motion_between_rois(
    prev_roi_img: np.ndarray,
    curr_roi_img: np.ndarray,
    roi_box: tuple[int, int, int, int],
    motion_thresh: int = MOTION_THRESH,
    area_min: int = AREA_MIN,
) -> list[tuple[int, int, int, int]]:

    # 안전장치: 혹시라도 shape가 다르면 비교하지 않음
    if prev_roi_img.shape != curr_roi_img.shape:
        return []

    diff = cv2.absdiff(prev_roi_img, curr_roi_img)
    _, thresh = cv2.threshold(diff, motion_thresh, 255, cv2.THRESH_BINARY)
    thresh = cv2.dilate(thresh, np.ones((5, 5), np.uint8), 1)

    contours, _ = cv2.findContours(
        thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    x1, y1, x2, y2 = roi_box
    motion_boxes: list[tuple[int, int, int, int]] = []

    for cnt in contours:
        if cv2.contourArea(cnt) < area_min:
            continue

        rx, ry, rw, rh = cv2.boundingRect(cnt)
        gx1 = x1 + rx
        gy1 = y1 + ry
        gx2 = x1 + rx + rw
        gy2 = y1 + ry + rh
        motion_boxes.append((gx1, gy1, gx2, gy2))

    return motion_boxes


# ============================================================
# 메인 루프: (ROI 설정 → now/preprocess → prev와 비교 → prev 갱신) 반복
# ============================================================

def motion_detector_main():
    ser = serial.Serial(SERIAL_PORT, BAUDRATE)
    time.sleep(2)

    landmarker = load_hand_landmarker(LANDMARKER_MODEL_PATH)
    if landmarker is None:
        print("[warn] running without hand ROI (always full frame).")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[error] cannot open camera")
        return

    frame_idx = 0
    last_roi_box: tuple[int, int, int, int] | None = None  
    prev_roi_box: tuple[int, int, int, int] | None = None  
    prev_roi_img: np.ndarray | None = None                 

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_idx += 1

        roi_box = get_roi_box(frame, landmarker, frame_idx, last_roi_box)
        last_roi_box = roi_box

        curr_roi_img = extract_and_preprocess_roi(frame, roi_box)

        motion_boxes: list[tuple[int, int, int, int]] = []

        if curr_roi_img is not None:
            if prev_roi_img is not None and prev_roi_box == roi_box:
                motion_boxes = detect_motion_between_rois(
                    prev_roi_img, curr_roi_img, roi_box
                )
            prev_roi_img = curr_roi_img
            prev_roi_box = roi_box
        else:
            prev_roi_img = None
            prev_roi_box = None

        # ===== 시각화 =====
        display = frame.copy()

        # ROI 테두리
        x1, y1, x2, y2 = roi_box
        cv2.rectangle(display, (x1, y1), (x2, y2), (0, 255, 255), 2)

        # 모션 박스
        for gx1, gy1, gx2, gy2 in motion_boxes:
            cv2.rectangle(display, (gx1, gy1), (gx2, gy2), (0, 255, 0), 2)

        cv2.imshow("Hand ROI Motion Detector", display)

        if motion_boxes:
            ser.write(b'H')
        else:
            ser.write(b'L')

        print(motion_boxes)

        if cv2.waitKey(WAIT_MS) == 27:  # ESC
            break

    cap.release()
    ser.close()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    motion_detector_main()
