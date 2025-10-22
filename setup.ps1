# 초기 설정 스크립트
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  MIDI 게이트웨이 초기 설정" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# 1. 가상 환경 생성 확인
if (Test-Path ".\venv") {
    Write-Host "✓ 가상 환경이 이미 존재합니다" -ForegroundColor Green
} else {
    Write-Host "가상 환경 생성 중..." -ForegroundColor Yellow
    python -m venv venv
    Write-Host "✓ 가상 환경 생성 완료" -ForegroundColor Green
}

Write-Host ""

# 2. 패키지 설치
Write-Host "패키지 설치 중..." -ForegroundColor Yellow
& ".\venv\Scripts\pip" install -r requirements.txt
Write-Host "✓ 패키지 설치 완료" -ForegroundColor Green

Write-Host ""

# 3. 테스트
Write-Host "설치 확인 중..." -ForegroundColor Yellow
& ".\venv\Scripts\python" -c "import rtmidi; import mido; print('✓ 모든 패키지 설치 완료')" -ForegroundColor Green

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  ✓ 설정 완료!" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "다음 명령으로 게이트웨이를 실행할 수 있습니다:" -ForegroundColor White
Write-Host ""
Write-Host "  # 수신 전용 모드" -ForegroundColor Yellow
Write-Host "  .\activate.ps1" -ForegroundColor Cyan
Write-Host ""
Write-Host "  # 송수신 양방향 모드" -ForegroundColor Yellow
Write-Host "  .\activate.ps1 -Remote '192.168.1.100'" -ForegroundColor Cyan
Write-Host ""
Write-Host "자세한 사용법은 QUICK_START.md를 참고하세요." -ForegroundColor White
Write-Host ""
