# ✅ 설정 완료!

## 가상 환경 설정 완료

모든 패키지가 가상 환경(`venv`)에 설치되었습니다.

```
c:\DevAT\midi-ex\venv\
├── Scripts\
│   ├── python.exe          # 가상 환경 Python
│   ├── pip.exe             # 가상 환경 pip
│   └── Activate.ps1        # 활성화 스크립트
└── Lib\
    └── site-packages\      # 설치된 패키지들
        ├── rtmidi\
        ├── mido\
        ├── colorama\
        └── ...
```

---

## 설치된 패키지

| 패키지 | 버전 | 용도 |
|--------|------|------|
| **python-rtmidi** | 1.5.8 | Windows MIDI 입출력 |
| **mido** | 1.3.3 | MIDI 메시지 처리 |
| **colorama** | 0.4.6 | 컬러 출력 |
| **netifaces** | 0.11.0 | 네트워크 인터페이스 |

---

## 🚀 이제 시작하세요!

### 방법 1: 간단한 방법 (추천)

```powershell
# 게이트웨이 실행 (자동으로 가상 환경 활성화)
.\activate.ps1
```

### 방법 2: 수동 활성화

```powershell
# 가상 환경 활성화
.\venv\Scripts\Activate.ps1

# 게이트웨이 실행
python midi_gateway.py --port 5004
```

---

## 양방향 연결 예제

### 컴퓨터 A (192.168.1.10)
```powershell
.\activate.ps1 -Remote "192.168.1.20"
```

### 컴퓨터 B (192.168.1.20)
```powershell
.\activate.ps1 -Remote "192.168.1.10"
```

**결과**: 두 컴퓨터가 MIDI를 양방향으로 주고받습니다! 🎵

---

## 실행 화면

```
가상 환경 활성화 중...

============================================================
  MIDI 양방향 게이트웨이
============================================================

송수신 모드: 원격 호스트 192.168.1.20 로 송신

=== 사용 가능한 MIDI 포트 ===

[입력 포트]
  [0] loopMIDI Port
  [1] MIDI Keyboard

[출력 포트]
  [0] Microsoft GS Wavetable Synth

MIDI 입력 포트 선택 (번호 입력, 없으면 Enter): 1
MIDI 출력 포트 선택 (번호 입력, 없으면 Enter): 0

✓ MIDI 입력: MIDI Keyboard
✓ MIDI 출력: Microsoft GS Wavetable Synth
✓ 네트워크 수신: 0.0.0.0:5004
✓ 네트워크 송신: 192.168.1.20:5004

================================================================================
  MIDI 양방향 게이트웨이 시작
================================================================================
  수신 포트: 5004
  송신 대상: 192.168.1.20:5004
================================================================================

게이트웨이 실행 중... (Ctrl+C로 종료)

[10:30:15.123] IN→NET  | Note ON  Ch: 1 Note: 60 Vel:100
[10:30:15.456] NET→OUT | Note ON  Ch: 1 Note: 64 Vel: 80
```

---

## 주요 명령어

```powershell
# 게이트웨이 실행 (수신 전용)
.\activate.ps1

# 게이트웨이 실행 (송수신)
.\activate.ps1 -Remote "192.168.1.100"

# 다른 포트 사용
.\activate.ps1 -Remote "192.168.1.100" -Port 5005

# 직접 Python 실행
venv\Scripts\python midi_gateway.py --port 5004 --remote 192.168.1.100

# 테스트
.\run_test.ps1

# 예제
.\run_example.ps1
```

---

## 가상 환경 관리

### 가상 환경 재설정
```powershell
# 기존 가상 환경 삭제
Remove-Item -Recurse venv

# 새로 설정
.\setup.ps1
```

### 패키지 업데이트
```powershell
venv\Scripts\pip install --upgrade -r requirements.txt
```

### 새 패키지 설치
```powershell
venv\Scripts\pip install 패키지이름
```

---

## 문제 해결

### Q: "가상 환경이 활성화되지 않습니다"
A: PowerShell 실행 정책을 확인하세요:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Q: "MIDI 포트가 없습니다"
A: [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html)를 설치하세요.

### Q: "네트워크 연결이 안됩니다"
A: 방화벽 설정을 확인하세요:
```powershell
netsh advfirewall firewall add rule name="MIDI Gateway" dir=in action=allow protocol=UDP localport=5004
```

---

## 다음 단계

1. **QUICK_START.md** - 빠른 시작 가이드 읽기
2. **GATEWAY_GUIDE.md** - 자세한 사용법 학습
3. **다른 컴퓨터에서 같은 프로그램 실행** - 네트워크 연결
4. **MIDI 메시지 송수신** - 실시간 모니터링

---

**온페님, 이제 모든 준비가 완료되었습니다!** 🎉

`.\activate.ps1` 명령으로 게이트웨이를 시작하세요!
