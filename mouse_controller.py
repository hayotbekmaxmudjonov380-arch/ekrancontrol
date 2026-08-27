"""
MouseController - Mouse boshqarish moduli
PyAutoGUI orqali gesture'larni mouse harakatlariga aylantirish
"""

import pyautogui
import time
import math

pyautogui.PAUSE = 0.01
pyautogui.FAILSAFE = True


class MouseController:
    """Gesture'larni mouse harakatlariga aylantiruvchi kontroller."""

    def __init__(self, config=None):
        self.config = config or {}
        mc = self.config.get('mouse_control', {})
        self.sensitivity = mc.get('sensitivity', 3.0)
        self.smoothing = mc.get('smoothing', 0.5)
        self.click_delay = mc.get('click_delay_ms', 300) / 1000.0
        self.scroll_speed = mc.get('scroll_speed', 5)
        self.deadzone = mc.get('deadzone_radius', 15)

        self.screen_w, self.screen_h = pyautogui.size()

        # Smooth harakat uchun oldingi pozitsiya
        self.prev_x = None
        self.prev_y = None
        self.smooth_x = None
        self.smooth_y = None

        # Klik debounce
        self.last_click_time = 0
        self.last_gesture = None

        # Drag holati
        self.is_dragging = False
        self.drag_started = False

        # Pause holati
        self.is_paused = False

    def update_config(self, config):
        """Sozlamalarni yangilash."""
        self.config = config
        mc = self.config.get('mouse_control', {})
        self.sensitivity = mc.get('sensitivity', 3.0)
        self.smoothing = mc.get('smoothing', 0.5)
        self.click_delay = mc.get('click_delay_ms', 300) / 1000.0
        self.scroll_speed = mc.get('scroll_speed', 5)
        self.deadzone = mc.get('deadzone_radius', 15)
        self.screen_w, self.screen_h = pyautogui.size()

    def process_gesture(self, gesture, finger_pos=None):
        """
        Gesture'ni qabul qilib mos mouse harakatini bajarish.

        Args:
            gesture: gesture turi (str) - 'move', 'left_click', 'right_click',
                    'scroll_up', 'scroll_down', 'drag', 'double_click', 'pause'
            finger_pos: (x, y) barmoq koordinatalari (0-1 oraliqda, camera koordinatalari)
        """
        if gesture is None:
            # Qo'l ko'rinmasa, drag bo'lsa tugatish
            if self.is_dragging:
                self._end_drag()
            self.prev_x = None
            self.prev_y = None
            self.smooth_x = None
            self.smooth_y = None
            self.last_gesture = None
            return

        now = time.time()

        # Pause - barcha harakatlarni to'xtatish
        if gesture == 'pause':
            if self.is_dragging:
                self._end_drag()
            self.is_paused = True
            self.prev_x = None
            self.prev_y = None
            self.smooth_x = None
            self.smooth_y = None
            self.last_gesture = 'pause'
            return
        else:
            self.is_paused = False

        # Gesture o'zgarganini tekshirish
        gesture_changed = (gesture != self.last_gesture)

        # Move gesture
        if gesture == 'move' and finger_pos:
            if self.is_dragging:
                self._end_drag()
            self._move_cursor(finger_pos[0], finger_pos[1])
            self.last_gesture = gesture

        # Left click
        elif gesture == 'left_click':
            if self.is_dragging:
                self._end_drag()
            if gesture_changed and (now - self.last_click_time) > self.click_delay:
                pyautogui.click(button='left')
                self.last_click_time = now
            self.last_gesture = gesture
            self.prev_x = None
            self.prev_y = None

        # Right click
        elif gesture == 'right_click':
            if self.is_dragging:
                self._end_drag()
            if gesture_changed and (now - self.last_click_time) > self.click_delay:
                pyautogui.click(button='right')
                self.last_click_time = now
            self.last_gesture = gesture
            self.prev_x = None
            self.prev_y = None

        # Scroll up
        elif gesture == 'scroll_up':
            if self.is_dragging:
                self._end_drag()
            if gesture_changed:
                pyautogui.scroll(self.scroll_speed * 3)
            self.last_gesture = gesture
            self.prev_x = None
            self.prev_y = None

        # Scroll down
        elif gesture == 'scroll_down':
            if self.is_dragging:
                self._end_drag()
            if gesture_changed:
                pyautogui.scroll(-self.scroll_speed * 3)
            self.last_gesture = gesture
            self.prev_x = None
            self.prev_y = None

        # Drag (pinch)
        elif gesture == 'drag' and finger_pos:
            if not self.is_dragging:
                self._start_drag()
            self._move_cursor(finger_pos[0], finger_pos[1])
            self.last_gesture = gesture

        # Double click
        elif gesture == 'double_click':
            if self.is_dragging:
                self._end_drag()
            if gesture_changed and (now - self.last_click_time) > self.click_delay:
                pyautogui.doubleClick(button='left')
                self.last_click_time = now
            self.last_gesture = gesture
            self.prev_x = None
            self.prev_y = None

    def _move_cursor(self, norm_x, norm_y):
        """Kursor holatini yangilash (smooth harakat bilan)."""
        # Camera koordinatalarini ekran koordinatalariga o'tkazish
        # Camera oynada x chapdan o'ngga, y tepadan pastga
        # Ekranda ham x chapdan o'ngga, y tepadan pastga
        target_x = norm_x * self.screen_w
        target_y = norm_y * self.screen_h

        # Smooth filtering (exponential moving average)
        if self.smooth_x is None or self.prev_x is None:
            self.smooth_x = target_x
            self.smooth_y = target_y
        else:
            # Harakat tezligini hisoblash
            dx = target_x - self.prev_x
            dy = target_y - self.prev_y
            dist = math.hypot(dx, dy)

            # Deadzone - juda kichik harakatlarni e'tiborsiz qoldirish
            if dist < self.deadzone * (self.screen_w / 640):
                return

            alpha = 1.0 - self.smoothing
            self.smooth_x = self.smooth_x * self.smoothing + target_x * alpha
            self.smooth_y = self.smooth_y * self.smoothing + target_y * alpha

        # Harakat tezligini hisoblash (sensitivity bilan)
        if self.prev_x is not None:
            dx = (self.smooth_x - self.prev_x) * self.sensitivity
            dy = (self.smooth_y - self.prev_y) * self.sensitivity
            pyautogui.moveRel(dx, dy, duration=0)

        self.prev_x = target_x
        self.prev_y = target_y

    def _start_drag(self):
        """Drag/pull boshlash."""
        if not self.is_dragging:
            pyautogui.mouseDown(button='left')
            self.is_dragging = True
            self.drag_started = True

    def _end_drag(self):
        """Drag/pull tugatish."""
        if self.is_dragging:
            pyautogui.mouseUp(button='left')
            self.is_dragging = False
            self.drag_started = False

    def reset(self):
        """Kontrollerni boshlang'ich holatga qaytarish."""
        if self.is_dragging:
            self._end_drag()
        self.prev_x = None
        self.prev_y = None
        self.smooth_x = None
        self.smooth_y = None
        self.last_gesture = None
        self.is_paused = False
