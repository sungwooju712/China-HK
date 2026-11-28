@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0"
title 중국 주식 월간 스크리닝

echo.
echo  중국 주식 월간 스크리닝 (파이썬 실행 모드)
echo  ====================================================
echo  exe 없이 파이썬으로 바로 실행하는 방법입니다.
echo.

set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY (
  where py >nul 2>nul && set "PY=py -3"
)
if not defined PY goto NOPYTHON

%PY% -c "import sys; sys.exit(0 if sys.version_info[:2]>=(3,9) else 1)" >nul 2>nul
if errorlevel 1 goto OLDPYTHON

echo  필요한 패키지를 확인합니다(처음 한 번만 오래 걸립니다)...
%PY% -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto NODEPS

echo.
echo  데이터를 받아 보고서를 만듭니다. 잠시만 기다려 주세요...
echo.
%PY% -m cn_screener.cli %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" goto FAILED

echo.
echo  완료했습니다. reports 폴더를 엽니다.
if exist "reports" start "" "reports"
goto END

:NOPYTHON
echo.
echo  [안내] 파이썬이 설치되어 있지 않습니다.
echo         https://www.python.org/downloads/windows/ 에서 설치하신 뒤
echo         설치 첫 화면의 "Add python.exe to PATH" 를 꼭 체크해 주세요.
echo         또는 이 폴더의 중국주식스크리닝.exe 를 실행하시면 파이썬 없이도 됩니다.
goto WAIT

:OLDPYTHON
echo.
echo  [안내] 파이썬 3.9 이상이 필요합니다. 현재 버전이 낮습니다.
echo         최신 파이썬을 설치한 뒤 다시 실행해 주세요.
goto WAIT

:NODEPS
echo.
echo  [안내] 필요한 패키지 설치에 실패했습니다. 인터넷 연결을 확인해 주세요.
goto WAIT

:FAILED
echo.
echo  [안내] 실행 중 오류가 발생했습니다. reports 폴더의 error.log 를 확인해 주세요.
goto WAIT

:WAIT
echo.
pause

:END
endlocal
