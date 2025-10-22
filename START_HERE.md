# 🎵 MIDI 양방향 게이트웨이 - 시작하기

## 📋 현재 상태

✅ **가상 환경 설정 완료**
✅ **모든 패키지 설치 완료**
✅ **프로그램 준비 완료**

---

## 🚀 지금 바로 시작하세요!

### 1단계: 게이트웨이 실행

```powershell
.\activate.ps1
```

이 명령 하나로:
- 가상 환경 자동 활성화
- MIDI 포트 선택 메뉴 표시
- 게이트웨이 시작

### 2단계: MIDI 포트 선택

프로그램이 시작되면 MIDI 포트를 선택하라는 메시지가 나타납니다.

```
MIDI 입력 포트 선택 (번호 입력, 없으면 Enter): 
MIDI 출력 포트 선택 (번호 입력, 없으면 Enter): 
```

### 3단계: 실시간 모니터링

MIDI 메시지가 실시간으로 표시됩니다:

```
[10:30:15.123] IN→NET  | Note ON  Ch: 1 Note: 60 Vel:100
[10:30:15.456] NET→OUT | Note ON  Ch: 1 Note: 64 Vel: 80

[ 통계 ]────────────────────────────────────────────
실행 시간: 5.2초
MIDI 입력 → 네트워크: 2 메시지
네트워크 → MIDI 출력: 2 메시지
```

---

## 🌐 다른 컴퓨터와 연결

### 컴퓨터 A에서:
```powershell
.\activate.ps1 -Remote "192.168.1.20"
```

### 컴퓨터 B에서:
```powershell
.\activate.ps1 -Remote "192.168.1.10"
```

**완료!** 이제 두 컴퓨터가 MIDI를 양방향으로 주고받습니다.

---

## 📚 문서 가이드

| 문서 | 설명 |
|------|------|
| **QUICK_START.md** | 5분 안에 시작하기 |
| **GATEWAY_GUIDE.md** | 자세한 사용법 및 고급 기능 |
| **SETUP_COMPLETE.md** | 설정 상세 정보 |
| **GUIDE.md** | 문제 해결 및 팁 |
| **PROJECT_SUMMARY.md** | 기술 정보 |

---

## 🎯 주요 기능

✅ **양방향 통신** - 송신과 수신을 동시에 처리
✅ **실시간 모니터링** - 모든 MIDI 메시지를 화면에 표시
✅ **자동 통계** - 5초마다 송수신 현황 업데이트
✅ **다중 연결** - 여러 컴퓨터 동시 연결 가능
✅ **저지연** - 네트워크 기반 RTP-MIDI 프로토콜

---

## 💡 팁

### MIDI 포트가 없는 경우
[loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html)를 설치하여 가상 MIDI 포트를 만드세요.

### 방화벽 설정
```powershell
netsh advfirewall firewall add rule name="MIDI Gateway" dir=in action=allow protocol=UDP localport=5004
```

### IP 주소 확인
```powershell
ipconfig
```

---

## 🔧 명령어 참고

```powershell
# 수신 전용 (다른 곳에서 연결 대기)
.\activate.ps1

# 송수신 양방향
.\activate.ps1 -Remote "192.168.1.100"

# 다른 포트 사용
.\activate.ps1 -Remote "192.168.1.100" -Port 5005

# 테스트 실행
.\run_test.ps1

# 간단한 예제
.\run_example.ps1

# 직접 Python 실행
venv\Scripts\python midi_gateway.py --help
```

---

## ❓ 자주 묻는 질문

**Q: 게이트웨이를 종료하려면?**
A: `Ctrl+C`를 누르세요.

**Q: 다시 실행하려면?**
A: `.\activate.ps1` 명령을 다시 실행하세요.

**Q: 가상 환경을 재설정하려면?**
A: `.\setup.ps1` 명령을 실행하세요.

**Q: 다른 포트를 사용하려면?**
A: `.\activate.ps1 -Port 5005` 명령을 사용하세요.

---

## 📞 지원

문제가 발생하면:
1. **GUIDE.md** - 문제 해결 섹션 확인
2. **GATEWAY_GUIDE.md** - 자세한 설정 정보 확인
3. **SETUP_COMPLETE.md** - 설정 관련 정보 확인

---

**준비 완료! 이제 `.\activate.ps1` 명령으로 게이트웨이를 시작하세요!** 🎵
