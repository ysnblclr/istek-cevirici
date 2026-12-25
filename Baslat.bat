@echo off
setlocal
chcp 65001 >nul
title Istek cevirici
cd /d "%~dp0"

if not exist "sunucu.py" goto zip
if not exist "web\index.html" goto zip

call :python_bul
if defined PY goto baslat

echo Python bulunamadi, kuruluyor. Bu yalnizca ilk seferde olur...
where winget >nul 2>nul
if errorlevel 1 goto python_yok
winget install --id Python.Python.3.12 -e --scope user --accept-package-agreements --accept-source-agreements
call :python_bul
if not defined PY goto python_yok

:baslat
if not defined KISAYOL_YOK call :kisayol
%PY% sunucu.py
if errorlevel 1 pause
exit /b

:python_bul
set "PY="
py -3 -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>nul
if not errorlevel 1 set "PY=py -3" & exit /b
python -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>nul
if not errorlevel 1 set "PY=python" & exit /b
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set PY="%LocalAppData%\Programs\Python\Python312\python.exe"
exit /b

:kisayol
set "HEDEF=%~f0"
powershell -NoProfile -Command "$k=Join-Path ([Environment]::GetFolderPath('Desktop')) 'Istek cevirici.lnk'; $s=(New-Object -ComObject WScript.Shell).CreateShortcut($k); if($s.TargetPath -ne $env:HEDEF){$s.TargetPath=$env:HEDEF; $s.WorkingDirectory=Split-Path $env:HEDEF; $s.Save(); Write-Host 'Masaustune kisayol eklendi.'}" 2>nul
exit /b 0

:zip
echo Dosyalar eksik. ZIP dosyasina sag tikla, "Tumunu ayikla" de,
echo sonra cikan klasordeki Baslat.bat dosyasini calistir.
pause
exit /b 1

:python_yok
echo Python kurulamadi. https://www.python.org/downloads/ adresinden kur,
echo kurulumda "Add python.exe to PATH" kutusunu isaretle ve bu dosyayi yeniden ac.
pause
exit /b 1
