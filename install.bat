@echo off
chcp 65001 >nul 2>&1
echo ============================================================
echo   IP MIDI 전송 프로그램 설치
echo ============================================================
echo.

echo [1/3] Python 버전 확인 중...
python --version
if errorlevel 1 (
    echo.
    echo 오류: Python이 설치되지 않았습니다.
    echo Python 3.8 이상을 설치해주세요: https://www.python.org/
    pause
    exit /b 1
)
echo.

echo [2/3] 의존성 패키지 설치 중...
pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo 오류: 패키지 설치 실패
    pause
    exit /b 1
)
echo.

echo [3/3] 설치 확인 중...
python -c "import rtmidi; import mido; print('✓ 모든 패키지 설치 완료')"
if errorlevel 1 (
    echo.
    echo 경고: 일부 패키지가 제대로 설치되지 않았습니다.
    pause
    exit /b 1
)
echo.

echo ============================================================
echo   ✓ 설치 완료!
echo ============================================================
echo.
echo 다음 명령으로 프로그램을 실행할 수 있습니다:
echo.
echo   [양방향 게이트웨이 - 추천]
echo   .\run_gateway.ps1
echo   .\run_gateway.ps1 -Remote "192.168.1.100"
echo.
echo   [테스트]
echo   .\run_test.ps1
echo   .\run_example.ps1
echo.
echo 자세한 사용법은 GATEWAY_GUIDE.md를 참고하세요.
echo.
pause
