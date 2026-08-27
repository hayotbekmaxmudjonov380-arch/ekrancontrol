"""
Hand Control - Qo'l harakati bilan kompyuter boshqaruv tizimi
Windows desktop uchun.

Ishga tushirish: main.py ni ikki marta bosib (double-click) ishga tushiring.
Dastur system tray'da paydo bo'ladi va fon rejimda ishlaydi.
"""

import sys
import os

# Ishchi direktorni dastur joylashgan joyga o'rnatish
os.chdir(os.path.dirname(os.path.abspath(__file__)))

from system_tray_app import main

if __name__ == '__main__':
    main()
