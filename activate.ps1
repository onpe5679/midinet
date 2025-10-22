# 가상 환경 활성화 및 게이트웨이 실행
param(
    [string]$Remote = "",
    [int]$Port = 5004
)

# 가상 환경 활성화
Write-Host "가상 환경 활성화 중..." -ForegroundColor Cyan
& ".\venv\Scripts\Activate.ps1"

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  MIDI 양방향 게이트웨이" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

if ($Remote) {
    Write-Host "송수신 모드: 원격 호스트 $Remote 로 송신" -ForegroundColor Yellow
    python midi_gateway.py --port $Port --remote $Remote
} else {
    Write-Host "수신 전용 모드: 포트 $Port 에서 대기" -ForegroundColor Yellow
    python midi_gateway.py --port $Port
}
