@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 중국 주식 월간 스크리닝 - exe 빌드

echo.
echo  중국주식스크리닝.exe 를 만듭니다.
echo  (파이썬 3.9 이상과 인터넷 연결이 필요합니다)
echo.

where python >nul 2>nul
if errorlevel 1 goto NOPY

echo  패키지 설치 중...
python -m pip install --disable-pip-version-check -q -r requirements.txt
python -m pip install --disable-pip-version-check -q pyinstaller
if errorlevel 1 goto FAIL

echo  빌드 중... (2~5분 정도 걸립니다)
python -m PyInstaller --noconfirm --clean cn-screener.spec
if errorlevel 1 goto FAIL

echo.
echo  완료: dist\중국주식스크리닝.exe
echo  이 파일 하나만 다른 폴더로 복사해도 실행됩니다.
start "" "dist"
goto END

:NOPY
echo.
echo  [안내] 파이썬이 설치되어 있지 않습니다. https://www.python.org/downloads/windows/
goto END

:FAIL
echo.
echo  [안내] 빌드에 실패했습니다. 위 메시지를 확인해 주세요.

:END
echo.
pause
