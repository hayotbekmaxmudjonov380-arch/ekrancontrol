@echo off
chcp 65001 >nul
echo ============================================
echo   Hand Control - EXE Paketlash
echo ============================================
echo.

:: Virtual environment aktivatsiya qilish
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    echo [*] Virtual environment aktivatsiya qilindi
) else (
    echo [!] Virtual environment topilmadi. Pip orqali o'rnatilgan kutubxonalardan foydalaniladi.
)

echo.
echo [*] EXE fayl yaratilmoqda... (bu 1-3 daqiqa vaqt olishi mumkin)

pyinstaller --noconfirm --onefile --windowed --name "HandControl" \
    --icon "NONE" \
    --add-data "config.json;." \
    main.py

if exist "dist\HandControl.exe" (
    echo.
    echo ============================================
    echo   Muvaffaqiyat! EXE fayl yaratildi:
    echo   dist\HandControl.exe
    echo ============================================
    echo.
    echo Qo'shimcha: dist\HandControl.exe ni istalgan joyga ko'chiring va ishga tushiring.
    echo Muhim: config.json faylni EXE bilan bir xil papkaga joylashtiring.
) else (
    echo.
    echo [XATO] EXE fayl yaratilmadi. Xatolarni tepada ko'ring.
)

echo.
pause
