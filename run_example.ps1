# RTP-MIDI 간단한 예제 실행
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  RTP-MIDI 간단한 예제 실행" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

python example_simple.py loopback

Write-Host ""
Write-Host "완료! 아무 키나 누르세요..." -ForegroundColor Green
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
