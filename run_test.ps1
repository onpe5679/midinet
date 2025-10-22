# RTP-MIDI 프로토콜 테스트 실행
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  RTP-MIDI 프로토콜 테스트 실행" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

python test_rtp_midi.py

Write-Host ""
Write-Host "완료! 아무 키나 누르세요..." -ForegroundColor Green
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
