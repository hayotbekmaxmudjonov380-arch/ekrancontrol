# -*- coding: utf-8 -*-
"""
AdminPanel - Sozlamalar paneli
PyQt5 orqali dastur sozlamalarini boshqarish interfeysi
"""

import sys
import json
import os
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QGroupBox, QLabel, QSlider, QCheckBox,
    QPushButton, QComboBox, QSpinBox, QDoubleSpinBox,
    QFormLayout, QMessageBox, QScrollArea, QFrame
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QIcon, QColor, QPalette


class AdminPanel(QMainWindow):
    """Dastur sozlamalari paneli."""

    config_changed = pyqtSignal(dict)
    panel_closed = pyqtSignal()

    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        self.config = config or {}
        self.config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.json')
        self._init_ui()
        self._load_config_to_ui()

    def _init_ui(self):
        """UI elementlarini yaratish va joylashtirish."""
        self.setWindowTitle("Hand Control - Sozlamalar")
        self.setMinimumSize(520, 600)
        self.setWindowFlags(Qt.WindowCloseButtonHint | Qt.WindowMinimizeButtonHint)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        title = QLabel("  Qo'l Boshqaruv Sozlamalari")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        title.setStyleSheet("color: #2c3e50; padding: 5px;")
        main_layout.addWidget(title)

        self.tabs = QTabWidget()
        self.tabs.setFont(QFont("Segoe UI", 10))
        main_layout.addWidget(self.tabs)

        self._create_camera_tab()
        self._create_gesture_tab()
        self._create_mouse_tab()
        self._create_gesture_list_tab()

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.save_btn = QPushButton("  Saqlash")
        self.save_btn.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.save_btn.setMinimumHeight(36)
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60; color: white;
                border-radius: 5px; padding: 5px 25px;
            }
            QPushButton:hover { background-color: #2ecc71; }
            QPushButton:pressed { background-color: #1e8449; }
        """)
        self.save_btn.clicked.connect(self._save_config)
        btn_layout.addWidget(self.save_btn)

        self.reset_btn = QPushButton("  Boshlang'ich holat")
        self.reset_btn.setFont(QFont("Segoe UI", 10))
        self.reset_btn.setMinimumHeight(36)
        self.reset_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c; color: white;
                border-radius: 5px; padding: 5px 25px;
            }
            QPushButton:hover { background-color: #ec7063; }
            QPushButton:pressed { background-color: #c0392b; }
        """)
        self.reset_btn.clicked.connect(self._reset_config)
        btn_layout.addWidget(self.reset_btn)

        main_layout.addLayout(btn_layout)

        self.setStyleSheet("""
            QMainWindow { background-color: #f5f6fa; }
            QTabWidget::pane { border: 1px solid #dcdde1; border-radius: 5px; background: white; }
            QTabBar::tab {
                background: #dcdde1; padding: 8px 18px; margin-right: 2px;
                border-top-left-radius: 5px; border-top-right-radius: 5px;
                font-weight: bold;
            }
            QTabBar::tab:selected { background: white; color: #2c3e50; }
            QGroupBox {
                font-weight: bold; border: 1px solid #dcdde1;
                border-radius: 5px; margin-top: 10px; padding-top: 15px;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
            QLabel { color: #2c3e50; }
            QSlider::groove:horizontal {
                border: 1px solid #bbb; background: #ddd; height: 6px; border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #3498db; border: 1px solid #2980b9;
                width: 16px; margin: -5px 0; border-radius: 8px;
            }
        """)

    def _create_camera_tab(self):
        """Kamera sozlamalari tab'ini yaratish."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout(container)

        cam_group = QGroupBox("Kamera")
        cam_form = QFormLayout()

        self.camera_combo = QComboBox()
        self.camera_combo.addItem("Kamera 0 (Bosh kamera)", 0)
        self.camera_combo.addItem("Kamera 1", 1)
        self.camera_combo.addItem("Kamera 2", 2)
        cam_form.addRow("Kamera tanlash:", self.camera_combo)

        self.resolution_combo = QComboBox()
        self.resolution_combo.addItem("640x480", "640x480")
        self.resolution_combo.addItem("1280x720 (HD)", "1280x720")
        self.resolution_combo.addItem("1920x1080 (Full HD)", "1920x1080")
        cam_form.addRow("O'lcham:", self.resolution_combo)

        self.fps_spin = QSpinBox()
        self.fps_spin.setRange(10, 60)
        self.fps_spin.setValue(30)
        cam_form.addRow("FPS:", self.fps_spin)

        cam_group.setLayout(cam_form)
        layout.addWidget(cam_group)

        view_group = QGroupBox("Ko'rish")
        view_form = QFormLayout()

        self.preview_check = QCheckBox("Kamera ko'rinishini ko'rsatish")
        self.preview_check.setChecked(True)
        view_form.addRow(self.preview_check)

        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(50, 255)
        self.opacity_slider.setValue(180)
        self.opacity_label = QLabel("180")
        opacity_layout = QHBoxLayout()
        opacity_layout.addWidget(self.opacity_slider)
        opacity_layout.addWidget(self.opacity_label)
        self.opacity_slider.valueChanged.connect(
            lambda v: self.opacity_label.setText(str(v))
        )
        view_form.addRow("Shaffoflik:", opacity_layout)

        view_group.setLayout(view_form)
        layout.addWidget(view_group)

        layout.addStretch()
        scroll.setWidget(container)
        self.tabs.addTab(scroll, "  Kamera  ")

    def _create_gesture_tab(self):
        """Gesture aniqlash sozlamalari tab'ini yaratish."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout(container)

        det_group = QGroupBox("Aniqlash aniqligi")
        det_form = QFormLayout()

        self.detection_slider = QSlider(Qt.Horizontal)
        self.detection_slider.setRange(30, 100)
        self.detection_slider.setValue(70)
        self.detection_label = QLabel("0.70")
        det_layout = QHBoxLayout()
        det_layout.addWidget(self.detection_slider)
        det_layout.addWidget(self.detection_label)
        self.detection_slider.valueChanged.connect(
            lambda v: self.detection_label.setText(f"{v/100:.2f}")
        )
        det_form.addRow("Aniqlash ishonchliligi:", det_layout)

        self.tracking_slider = QSlider(Qt.Horizontal)
        self.tracking_slider.setRange(30, 100)
        self.tracking_slider.setValue(50)
        self.tracking_label = QLabel("0.50")
        track_layout = QHBoxLayout()
        track_layout.addWidget(self.tracking_slider)
        track_layout.addWidget(self.tracking_label)
        self.tracking_slider.valueChanged.connect(
            lambda v: self.tracking_label.setText(f"{v/100:.2f}")
        )
        det_form.addRow("Kuzatish ishonchliligi:", track_layout)

        self.hand_count_spin = QSpinBox()
        self.hand_count_spin.setRange(1, 2)
        self.hand_count_spin.setValue(1)
        det_form.addRow("Qo'l soni:", self.hand_count_spin)

        det_group.setLayout(det_form)
        layout.addWidget(det_group)
        layout.addStretch()
        scroll.setWidget(container)
        self.tabs.addTab(scroll, "  Gesture  ")

    def _create_mouse_tab(self):
        """Mouse boshqarish sozlamalari tab'ini yaratish."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout(container)

        sens_group = QGroupBox("Sensitivlik va Tezlik")
        sens_form = QFormLayout()

        self.sensitivity_spin = QDoubleSpinBox()
        self.sensitivity_spin.setRange(0.5, 10.0)
        self.sensitivity_spin.setSingleStep(0.5)
        self.sensitivity_spin.setValue(3.0)
        self.sensitivity_spin.setDecimals(1)
        sens_form.addRow("Sensitivlik:", self.sensitivity_spin)

        self.smoothing_slider = QSlider(Qt.Horizontal)
        self.smoothing_slider.setRange(0, 90)
        self.smoothing_slider.setValue(50)
        self.smoothing_label = QLabel("0.50")
        smooth_layout = QHBoxLayout()
        smooth_layout.addWidget(self.smoothing_slider)
        smooth_layout.addWidget(self.smoothing_label)
        self.smoothing_slider.valueChanged.connect(
            lambda v: self.smoothing_label.setText(f"{v/100:.2f}")
        )
        sens_form.addRow("Sillik (smoothing):", smooth_layout)

        self.deadzone_slider = QSlider(Qt.Horizontal)
        self.deadzone_slider.setRange(1, 50)
        self.deadzone_slider.setValue(15)
        self.deadzone_label = QLabel("15")
        dz_layout = QHBoxLayout()
        dz_layout.addWidget(self.deadzone_slider)
        dz_layout.addWidget(self.deadzone_label)
        self.deadzone_slider.valueChanged.connect(
            lambda v: self.deadzone_label.setText(str(v))
        )
        sens_form.addRow("O'lik zona (deadzone):", dz_layout)

        sens_group.setLayout(sens_form)
        layout.addWidget(sens_group)

        click_group = QGroupBox("Klik va Skroll")
        click_form = QFormLayout()

        self.click_delay_spin = QSpinBox()
        self.click_delay_spin.setRange(100, 2000)
        self.click_delay_spin.setSingleStep(50)
        self.click_delay_spin.setValue(300)
        self.click_delay_spin.setSuffix(" ms")
        click_form.addRow("Klik kechikishi:", self.click_delay_spin)

        self.scroll_speed_spin = QSpinBox()
        self.scroll_speed_spin.setRange(1, 20)
        self.scroll_speed_spin.setValue(5)
        click_form.addRow("Skroll tezligi:", self.scroll_speed_spin)

        click_group.setLayout(click_form)
        layout.addWidget(click_group)

        layout.addStretch()
        scroll.setWidget(container)
        self.tabs.addTab(scroll, "  Mouse  ")

    def _create_gesture_list_tab(self):
        """Gesture ro'yxati va tavsiflari tab'ini yaratish."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout(container)

        gesture_info = QGroupBox("Gesture'lar ro'yxati")
        gesture_layout = QVBoxLayout()

        gestures_data = [
            ("move", "Ko'rsatkich barmoq", "Kursorni boshqarish", True),
            ("left_click", "Mushtayopgan qo'l", "Chap sichqoncha tugmasini bosish", True),
            ("right_click", "Ikki barmoq (V belgisi)", "O'ng sichqoncha tugmasini bosish", True),
            ("scroll_up", "Kaft tepaga", "Tepaga skroll", True),
            ("scroll_down", "Kaft pastga", "Pastga skroll", True),
            ("drag", "Bosh barmoq + ko'rsatkich", "Ushlab ko'chirish (drag & drop)", True),
            ("double_click", "Bosh barmoq + o'rta barmoq", "Ikki marta bosish", True),
            ("pause", "Ochiq kaft (5 barmoq)", "Boshqaruvni to'xtatish", True),
        ]

        self.gesture_checks = {}
        for key, name, desc, default in gestures_data:
            row = QWidget()
            h = QHBoxLayout(row)
            h.setContentsMargins(0, 2, 0, 2)

            check = QCheckBox()
            check.setChecked(default)
            self.gesture_checks[key] = check

            name_label = QLabel(f"<b>{name}</b>")
            name_label.setMinimumWidth(160)

            desc_label = QLabel(desc)
            desc_label.setStyleSheet("color: #7f8c8d; font-size: 11px;")

            h.addWidget(check)
            h.addWidget(name_label)
            h.addWidget(desc_label)
            h.addStretch()
            gesture_layout.addWidget(row)

        gesture_info.setLayout(gesture_layout)
        layout.addWidget(gesture_info)

        info_group = QGroupBox("Foydali ma'lumot")
        info_layout = QVBoxLayout()
        info_text = QLabel(
            "<b>Qo'l boshqaruv uchun maslahatlar:</b><br><br>"
            "1. Yaxshi yoritilgan muhitda ishlatting<br>"
            "2. Kamerani ko'z darajasiga o'rnatib qo'ying<br>"
            "3. Orqa fon soddaligini ta'minlang<br>"
            "4. Harakatlaringizni silliq va aniq qiling<br>"
            "5. Gesture'lar orasida 1-2 soniya pauza qiling<br><br>"
            "<b>Tezkor tugmalar:</b><br>"
            "- Pause gesture (ochiq kaft) boshqaruvni to'xtatadi<br>"
            "- System tray'dan dasturni to'xtatish mumkin"
        )
        info_text.setWordWrap(True)
        info_text.setStyleSheet("color: #2c3e50; font-size: 11px; line-height: 1.5;")
        info_layout.addWidget(info_text)
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        layout.addStretch()
        scroll.setWidget(container)
        self.tabs.addTab(scroll, "  Gesture ro'yxati  ")

    def _load_config_to_ui(self):
        """Config fayldan qiymatlarni UI elementlariga yuklash."""
        cfg = self.config
        cam = cfg.get('camera', {})
        gest = cfg.get('gesture', {})
        mc = cfg.get('mouse_control', {})
        gestures_cfg = cfg.get('gestures', {})
        ui_cfg = cfg.get('ui', {})

        self.camera_combo.setCurrentIndex(cam.get('device_index', 0))
        res = f"{cam.get('resolution_width', 640)}x{cam.get('resolution_height', 480)}"
        idx = self.resolution_combo.findData(res)
        if idx >= 0:
            self.resolution_combo.setCurrentIndex(idx)
        self.fps_spin.setValue(cam.get('fps', 30))

        self.preview_check.setChecked(ui_cfg.get('show_preview', True))
        self.opacity_slider.setValue(ui_cfg.get('preview_opacity', 180))

        det_conf = int(gest.get('detection_confidence', 0.7) * 100)
        self.detection_slider.setValue(det_conf)
        track_conf = int(gest.get('tracking_confidence', 0.5) * 100)
        self.tracking_slider.setValue(track_conf)
        self.hand_count_spin.setValue(gest.get('max_num_hands', 1))

        self.sensitivity_spin.setValue(mc.get('sensitivity', 3.0))
        smooth_val = int(mc.get('smoothing', 0.5) * 100)
        self.smoothing_slider.setValue(smooth_val)
        self.deadzone_slider.setValue(mc.get('deadzone_radius', 15))
        self.click_delay_spin.setValue(int(mc.get('click_delay_ms', 300)))
        self.scroll_speed_spin.setValue(mc.get('scroll_speed', 5))

        for key, check in self.gesture_checks.items():
            if key in gestures_cfg:
                check.setChecked(gestures_cfg[key].get('enabled', True))

    def _build_config_from_ui(self):
        """UI elementlaridan config lug'atini yaratish."""
        res_text = self.resolution_combo.currentData()
        if res_text:
            w, h = res_text.split('x')
        else:
            w, h = '640', '480'

        gestures_cfg = {}
        gesture_descriptions = {
            'move': "Ko'rsatkich barmoq bilan harakatlanish",
            'left_click': "Mushtayopgan qo'l - chap klik",
            'right_click': "Ikki barmoq - o'ng klik",
            'scroll_up': "Kaft tepaga - tepaga skroll",
            'scroll_down': "Kaft pastga - pastga skroll",
            'drag': "Bosh barmoq + ko'rsatkich - ushlab ko'chirish",
            'double_click': "Bosh barmoq + o'rta barmoq - ikki marta bosish",
            'pause': "Ochiq kaft - to'xtatish",
        }
        for key, check in self.gesture_checks.items():
            gestures_cfg[key] = {
                'enabled': check.isChecked(),
                'description': gesture_descriptions.get(key, '')
            }

        config = {
            'camera': {
                'device_index': self.camera_combo.currentIndex(),
                'resolution_width': int(w),
                'resolution_height': int(h),
                'fps': self.fps_spin.value()
            },
            'gesture': {
                'detection_confidence': self.detection_slider.value() / 100.0,
                'tracking_confidence': self.tracking_slider.value() / 100.0,
                'max_num_hands': self.hand_count_spin.value()
            },
            'mouse_control': {
                'sensitivity': self.sensitivity_spin.value(),
                'smoothing': self.smoothing_slider.value() / 100.0,
                'click_delay_ms': self.click_delay_spin.value(),
                'scroll_speed': self.scroll_speed_spin.value(),
                'deadzone_radius': self.deadzone_slider.value()
            },
            'gestures': gestures_cfg,
            'ui': {
                'show_preview': self.preview_check.isChecked(),
                'preview_opacity': self.opacity_slider.value(),
                'language': 'uz'
            }
        }
        return config

    def _save_config(self):
        """Sozlamalarni faylga saqlash."""
        new_config = self._build_config_from_ui()
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(new_config, f, indent=4, ensure_ascii=False)
            self.config = new_config
            self.config_changed.emit(new_config)
            QMessageBox.information(self, "Muvaffaqiyat", "Sozlamalar muvaffaqiyatli saqlandi!")
        except Exception as e:
            QMessageBox.critical(self, "Xato", f"Sozlamalarni saqlashda xato: {e}")

    def _reset_config(self):
        """Sozlamalarni boshlang'ich holatga qaytarish."""
        reply = QMessageBox.question(
            self, "Tasdiqlash",
            "Sozlamalar boshlang'ich holatga qaytarilsinmi?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.camera_combo.setCurrentIndex(0)
            self.resolution_combo.setCurrentIndex(0)
            self.fps_spin.setValue(30)
            self.preview_check.setChecked(True)
            self.opacity_slider.setValue(180)
            self.detection_slider.setValue(70)
            self.tracking_slider.setValue(50)
            self.hand_count_spin.setValue(1)
            self.sensitivity_spin.setValue(3.0)
            self.smoothing_slider.setValue(50)
            self.deadzone_slider.setValue(15)
            self.click_delay_spin.setValue(300)
            self.scroll_speed_spin.setValue(5)
            for check in self.gesture_checks.values():
                check.setChecked(True)

    def closeEvent(self, event):
        """Oyna yopilganda signal yuborish."""
        self.panel_closed.emit()
        event.accept()
