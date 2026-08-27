"""
SystemTrayApp - Asosiy dastur: System Tray + Gesture Engine + Mouse Controller birlashtirish
Fon rejimda ishlaydi, System Tray orqali boshqariladi.
Kamera preview oynasi ko'rsatiladi (sozlamalarda yoqilgan bo'lsa).
"""

import sys
import os
import json
import time
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QSystemTrayIcon, QMenu, QAction,
    QWidget, QVBoxLayout, QLabel, QFrame, QMessageBox
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QPixmap, QImage, QIcon, QFont, QColor, QPainter, QPen

from gesture_engine import GestureEngine
from mouse_controller import MouseController
from admin_panel import AdminPanel


# Tray icon yaratish (PNG fayl bo'lmasa, programmatically yaratamiz)
def create_tray_icon():
    """Programmatic ravishda tray icon yaratish (tashqi rasm kerak emas)."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    # Qo'l silueti - doira va barmoqlar
    painter.setBrush(QColor(52, 152, 219))  # Blue
    painter.setPen(QPen(QColor(41, 128, 185), 2))

    # Qo'l kafti (oval)
    painter.drawEllipse(15, 20, 34, 38)

    # Barmoqlar
    painter.drawRoundedRect(20, 2, 6, 22, 3, 3)   # Bosh barmoq
    painter.drawRoundedRect(28, 0, 6, 24, 3, 3)   # Ko'rsatkich
    painter.drawRoundedRect(36, 2, 6, 22, 3, 3)   # O'rta
    painter.drawRoundedRect(44, 6, 5, 18, 3, 3)   # Nosimmon
    painter.drawRoundedRect(50, 14, 5, 14, 3, 3)  # Kichik barmoq

    # Status nuqta (yashil - faol)
    painter.setBrush(QColor(46, 204, 113))
    painter.setPen(QPen(QColor(39, 174, 96), 1))
    painter.drawEllipse(48, 48, 14, 14)

    painter.end()
    return QIcon(pixmap)


def create_paused_icon():
    """Paused holat uchun tray icon."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    # Kulrang qo'l
    painter.setBrush(QColor(149, 165, 166))
    painter.setPen(QPen(QColor(127, 140, 141), 2))
    painter.drawEllipse(15, 20, 34, 38)
    painter.drawRoundedRect(20, 2, 6, 22, 3, 3)
    painter.drawRoundedRect(28, 0, 6, 24, 3, 3)
    painter.drawRoundedRect(36, 2, 6, 22, 3, 3)
    painter.drawRoundedRect(44, 6, 5, 18, 3, 3)
    painter.drawRoundedRect(50, 14, 5, 14, 3, 3)

    # Qizil nuqta (pausa)
    painter.setBrush(QColor(231, 76, 60))
    painter.setPen(QPen(QColor(192, 57, 43), 1))
    painter.drawEllipse(48, 48, 14, 14)

    painter.end()
    return QIcon(pixmap)


class PreviewWindow(QWidget):
    """Kamera preview ko'rish oynasi - gesture'larni real-time ko'rish."""

    def __init__(self, opacity=180, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowStaysOnTopHint |
            Qt.FramelessWindowHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(320, 240)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)

        self.label = QLabel()
        self.label.setFixedSize(316, 236)
        self.label.setStyleSheet("background: black; border-radius: 5px;")
        self.label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.label)

        self.setWindowOpacity(opacity / 255.0)
        self._drag_pos = None

    def update_frame(self, frame):
        """Kadrni yangilash."""
        if frame is None:
            return
        h, w, ch = frame.shape
        bytes_per_line = ch * w
        q_img = QImage(frame.data, w, h, bytes_per_line, QImage.Format_RGB888).rgbSwapped()
        pixmap = QPixmap.fromImage(q_img)
        self.label.setPixmap(pixmap.scaled(316, 236, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def set_opacity(self, opacity):
        self.setWindowOpacity(opacity / 255.0)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self._drag_pos and event.buttons() == Qt.LeftButton:
            self.move(event.globalPos() - self._drag_pos)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None


class HandControlApp(QApplication):
    """Asosiy dastur klassi - System Tray + barcha modullarni boshqarish."""

    def __init__(self, config_path=None):
        super().__init__(sys.argv)

        # Config yuklash
        if config_path is None:
            config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.json')
        self.config_path = config_path
        self.config = self._load_config()

        # Modullar
        self.gesture_engine = GestureEngine(self.config)
        self.mouse_controller = MouseController(self.config)

        # Holat
        self.is_active = False
        self.preview_window = None
        self.admin_panel = None

        # System Tray
        self.tray_icon = QSystemTrayIcon(create_tray_icon(), self)
        self._create_tray_menu()
        self.tray_icon.setToolTip("Hand Control - Qo'l boshqaruv tizimi")
        self.tray_icon.show()

        # Timer - gesture'larni qayta ishlash uchun
        self.process_timer = QTimer()
        self.process_timer.timeout.connect(self._process_frame)
        self.process_timer.setInterval(16)  # ~60 FPS

        # Preview timer
        self.preview_timer = QTimer()
        self.preview_timer.timeout.connect(self._update_preview)
        self.preview_timer.setInterval(33)  # ~30 FPS

    def _load_config(self):
        """Config fayldan sozlamalarni yuklash."""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _save_config(self, config):
        """Config faylga saqlash."""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
            self.config = config
        except Exception:
            pass

    def _create_tray_menu(self):
        """System tray menyu yaratish."""
        menu = QMenu()
        menu.setFont(QFont("Segoe UI", 9))

        # Boshlash / To'xtatish
        self.toggle_action = QAction("  Boshlash", self)
        self.toggle_action.triggered.connect(self.toggle_control)
        menu.addAction(self.toggle_action)

        menu.addSeparator()

        # Preview ko'rsatish
        self.preview_action = QAction("  Kamera ko'rinishi", self)
        self.preview_action.setCheckable(True)
        self.preview_action.setChecked(self.config.get('ui', {}).get('show_preview', True))
        self.preview_action.triggered.connect(self.toggle_preview)
        menu.addAction(self.preview_action)

        # Holat ko'rsatkichi
        self.status_action = QAction("  Holat: Faol emas", self)
        self.status_action.setEnabled(False)
        menu.addAction(self.status_action)

        menu.addSeparator()

        # Sozlamalar
        settings_action = QAction("  Sozlamalar", self)
        settings_action.triggered.connect(self.show_admin_panel)
        menu.addAction(settings_action)

        menu.addSeparator()

        # Chiqish
        quit_action = QAction("  Chiqish", self)
        quit_action.triggered.connect(self.quit_app)
        menu.addAction(quit_action)

        self.tray_icon.setContextMenu(menu)

    def toggle_control(self):
        """Boshqaruvni boshlash yoki to'xtatish."""
        if self.is_active:
            self._stop_control()
        else:
            self._start_control()

    def _start_control(self):
        """Gesture boshqaruvni boshlash."""
        try:
            self.gesture_engine.start()
            self.process_timer.start()
            self.preview_timer.start()
            self.is_active = True

            self.toggle_action.setText("  To'xtatish")
            self.status_action.setText("  Holat: Faol")
            self.tray_icon.setIcon(create_tray_icon())
            self.tray_icon.setToolTip("Hand Control - ISHLAYAPTI")

            # Preview oynasini ko'rsatish
            if self.preview_action.isChecked() and self.preview_window is None:
                self._show_preview_window()
        except Exception as e:
            QMessageBox.critical(
                None, "Xato",
                f"Dasturni ishga tushirishda xato: {e}\n\n"
                "Kamera ulanganligini va boshqa dasturlar tomonidan ishlatilmasligini tekshiring."
            )

    def _stop_control(self):
        """Gesture boshqaruvni to'xtatish."""
        self.gesture_engine.stop()
        self.mouse_controller.reset()
        self.process_timer.stop()
        self.preview_timer.stop()
        self.is_active = False

        self.toggle_action.setText("  Boshlash")
        self.status_action.setText("  Holat: To'xtatilgan")
        self.tray_icon.setIcon(create_paused_icon())
        self.tray_icon.setToolTip("Hand Control - TO'XTATILGAN")

    def toggle_preview(self, checked):
        """Preview oynasini ko'rsatish/yashirish."""
        if checked:
            if self.preview_window is None:
                self._show_preview_window()
            else:
                self.preview_window.show()
        else:
            if self.preview_window:
                self.preview_window.hide()

    def _show_preview_window(self):
        """Preview oynasini yaratish va ko'rsatish."""
        opacity = self.config.get('ui', {}).get('preview_opacity', 180)
        self.preview_window = PreviewWindow(opacity)
        # Ekranning o'ng pastki burchagiga joylashtirish
        screen = self.primaryScreen().geometry()
        self.preview_window.move(
            screen.right() - 330,
            screen.bottom() - 250
        )
        self.preview_window.show()

    def _process_frame(self):
        """Gesture'ni aniqlash va mouse boshqarish."""
        gesture = self.gesture_engine.get_current_gesture()
        finger_pos = self.gesture_engine.get_index_finger_position()

        # Gesture yoqilganligini tekshirish
        if gesture and self.config.get('gestures', {}).get(gesture, {}).get('enabled', True):
            self.mouse_controller.process_gesture(gesture, finger_pos)
        else:
            self.mouse_controller.process_gesture(None)

    def _update_preview(self):
        """Preview oynasini yangilash."""
        if self.preview_window and self.preview_window.isVisible():
            frame = self.gesture_engine.get_frame()
            if frame is not None:
                self.preview_window.update_frame(frame)

    def show_admin_panel(self):
        """Admin panelini ko'rsatish."""
        if self.admin_panel is None or not self.admin_panel.isVisible():
            self.admin_panel = AdminPanel(self.config)
            self.admin_panel.config_changed.connect(self._on_config_changed)
            self.admin_panel.panel_closed.connect(self._on_panel_closed)
            self.admin_panel.show()
            self.admin_panel.activateWindow()

    def _on_config_changed(self, new_config):
        """Sozlamalar o'zgarganda."""
        self._save_config(new_config)
        self.mouse_controller.update_config(new_config)

        # Preview opacities
        if self.preview_window:
            self.preview_window.set_opacity(new_config.get('ui', {}).get('preview_opacity', 180))

        # Agar dastur faol bo'lsa, qayta boshlash kerak (kamera sozlamalari o'zgargan bo'lsa)
        if self.is_active:
            self._stop_control()
            self.gesture_engine = GestureEngine(new_config)
            self._start_control()

    def _on_panel_closed(self):
        """Admin panel yopilganda."""
        self.admin_panel = None

    def quit_app(self):
        """Dasturdan to'liq chiqish."""
        self._stop_control()
        if self.preview_window:
            self.preview_window.close()
        if self.admin_panel:
            self.admin_panel.close()
        self.tray_icon.hide()
        self.quit()

    def run(self):
        """Dasturni ishga tushirish."""
        sys.exit(self.exec_())


def main():
    """Entry point."""
    # High DPI qo'llab-quvvatlash
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.json')
    app = HandControlApp(config_path)
    app.run()


if __name__ == '__main__':
    main()
