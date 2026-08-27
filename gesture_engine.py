# -*- coding: utf-8 -*-
"""
GestureEngine - Qo'l harakatlarini aniqlash moduli
MediaPipe Hands + OpenCV orqali real-time qo'l kuzatish
"""

import cv2
import math
import threading
import mediapipe as mp


class GestureEngine:
    """Qo'l harakatlarini aniqlash va gesturalarni tanib olish dvigateli."""

    # MediaPipe qo'l landmark indekslari
    WRIST = 0
    THUMB_CMC = 1
    THUMB_MCP = 2
    THUMB_IP = 3
    THUMB_TIP = 4
    INDEX_MCP = 5
    INDEX_PIP = 6
    INDEX_DIP = 7
    INDEX_TIP = 8
    MIDDLE_MCP = 9
    MIDDLE_PIP = 10
    MIDDLE_DIP = 11
    MIDDLE_TIP = 12
    RING_MCP = 13
    RING_PIP = 14
    RING_DIP = 15
    RING_TIP = 16
    PINKY_MCP = 17
    PINKY_PIP = 18
    PINKY_DIP = 19
    PINKY_TIP = 20

    def __init__(self, config=None):
        self.config = config or {}
        cam_config = self.config.get('camera', {})
        gesture_config = self.config.get('gesture', {})

        self.cap = cv2.VideoCapture(cam_config.get('device_index', 0))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, cam_config.get('resolution_width', 640))
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cam_config.get('resolution_height', 480))
        self.cap.set(cv2.CAP_PROP_FPS, cam_config.get('fps', 30))

        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_styles = mp.solutions.drawing_styles

        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=gesture_config.get('max_num_hands', 1),
            min_detection_confidence=gesture_config.get('detection_confidence', 0.7),
            min_tracking_confidence=gesture_config.get('tracking_confidence', 0.5)
        )

        self.running = False
        self.frame = None
        self.hand_landmarks = None
        self.current_gesture = None
        self.prev_gesture = None
        self.gesture_start_time = 0
        self._lock = threading.Lock()
        self._thread = None

    def start(self):
        """Kamera oqimini va gesture aniqlashni boshlash."""
        if self.running:
            return
        self.running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Kamera oqimini to'xtatish."""
        self.running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3)
        if self.cap and self.cap.isOpened():
            self.cap.release()

    def _capture_loop(self):
        """Asosiy kamera oqim tsikli."""
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                continue

            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hands.process(rgb_frame)

            with self._lock:
                self.frame = frame
                self.hand_landmarks = None
                self.prev_gesture = self.current_gesture

                if results.multi_hand_landmarks:
                    self.hand_landmarks = results.multi_hand_landmarks[0]
                    self.current_gesture = self._detect_gesture(self.hand_landmarks)
                    self.mp_draw.draw_landmarks(
                        frame, self.hand_landmarks,
                        self.mp_hands.HAND_CONNECTIONS,
                        self.mp_styles.get_default_hand_landmarks_style(),
                        self.mp_styles.get_default_hand_connections_style()
                    )
                else:
                    self.current_gesture = None

    def _detect_gesture(self, landmarks):
        """Landmark'lardan gesture turi aniqlash."""
        lm = landmarks.landmark
        fingers_up = self._count_fingers_up(lm)
        fingers_count = sum(fingers_up.values())

        # Bosh barmoq + ko'rsatkich barmog'i yaqinlashganda = pinch/drag
        thumb_tip = lm[self.THUMB_TIP]
        index_tip = lm[self.INDEX_TIP]
        pinch_dist = math.hypot(thumb_tip.x - index_tip.x, thumb_tip.y - index_tip.y)

        # Bosh barmoq + o'rta barmoq yaqinlashganda = double click
        middle_tip = lm[self.MIDDLE_TIP]
        thumb_mid_dist = math.hypot(thumb_tip.x - middle_tip.x, thumb_tip.y - middle_tip.y)

        if pinch_dist < 0.05:
            return 'drag'

        if thumb_mid_dist < 0.05:
            return 'double_click'

        # Musht = barcha barmoqlar yopiq
        if fingers_count == 0:
            return 'left_click'

        # Ochiq kaft = barcha barmoqlar ochiq
        if fingers_count == 5:
            return 'pause'

        # Faqat ko'rsatkich barmoq = harakat
        if fingers_up['index'] and not fingers_up['middle'] and not fingers_up['ring'] and not fingers_up['pinky']:
            return 'move'

        # Ko'rsatkich + o'rta barmoq = o'ng klik
        if fingers_up['index'] and fingers_up['middle'] and not fingers_up['ring'] and not fingers_up['pinky']:
            return 'right_click'

        # Kaftni tepaga ko'tarish = scroll up
        wrist_y = lm[self.WRIST].y
        middle_mcp_y = lm[self.MIDDLE_MCP].y
        if wrist_y - middle_mcp_y > 0.15 and fingers_count >= 4:
            return 'scroll_up'

        # Kaftni pastga tushirish = scroll down
        if middle_mcp_y - wrist_y > 0.15 and fingers_count >= 4:
            return 'scroll_down'

        return None

    def _count_fingers_up(self, lm):
        """Har bir barmoqning ochiq/yopiq holatini aniqlash."""
        fingers = {
            'thumb': False,
            'index': False,
            'middle': False,
            'ring': False,
            'pinky': False
        }

        # Bosh barmoq - gorizontal tekshirish
        if lm[self.THUMB_TIP].x < lm[self.THUMB_IP].x:
            fingers['thumb'] = True

        # Qolgan barmoqlar - vertikal tekshirish
        if lm[self.INDEX_TIP].y < lm[self.INDEX_PIP].y:
            fingers['index'] = True
        if lm[self.MIDDLE_TIP].y < lm[self.MIDDLE_PIP].y:
            fingers['middle'] = True
        if lm[self.RING_TIP].y < lm[self.RING_PIP].y:
            fingers['ring'] = True
        if lm[self.PINKY_TIP].y < lm[self.PINKY_PIP].y:
            fingers['pinky'] = True

        return fingers

    def get_index_finger_position(self):
        """Ko'rsatkich barmoq koordinatalarini olish (0-1 oraliqda)."""
        with self._lock:
            if self.hand_landmarks:
                tip = self.hand_landmarks.landmark[self.INDEX_TIP]
                return (tip.x, tip.y)
        return None

    def get_palm_center(self):
        """Qo'l markazi koordinatalarini olish."""
        with self._lock:
            if self.hand_landmarks:
                lm = self.hand_landmarks.landmark
                cx = (lm[self.WRIST].x + lm[self.MIDDLE_MCP].x) / 2
                cy = (lm[self.WRIST].y + lm[self.MIDDLE_MCP].y) / 2
                return (cx, cy)
        return None

    def get_current_gesture(self):
        """Hozirgi gesture turi olish."""
        with self._lock:
            return self.current_gesture

    def get_frame(self):
        """Joriy kadr (frame) olish."""
        with self._lock:
            if self.frame is not None:
                return self.frame.copy()
        return None

    def is_running(self):
        return self.running
