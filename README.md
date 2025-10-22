# IP MIDI 전송 프로그램 (RTP-MIDI)

Windows 11 환경에서 RTP-MIDI 프로토콜을 사용한 네트워크 MIDI 송수신 프로그램입니다.

## 주요 기능

- **RTP-MIDI 프로토콜 구현** (RFC 4695 기반)
- **UDP/Multicast 기반 실시간 저지연 전송**
- **MIDI 1.0/2.0 메시지 지원**
- **Windows MIDI Services 연동**
- **송신/수신 모드 지원**

## 시스템 요구사항

- Windows 11 (MIDI 2.0/Windows MIDI Services 지원)
- Python 3.8 이상
- 필수 패키지: python-rtmidi, mido

## 빠른 시작 (Windows)

### 1. 초기 설정 (처음 한 번만)
```powershell
# 가상 환경 생성 및 패키지 설치
.\setup.ps1
```

### 2. 게이트웨이 실행
```powershell
# 수신 전용 모드
.\activate.ps1

# 송수신 양방향 모드
.\activate.ps1 -Remote "192.168.1.100"
```

### 3. 테스트
```powershell
# 테스트 실행
.\run_test.ps1

# 간단한 예제
.\run_example.ps1
```

## 사용 방법

### 🌟 양방향 게이트웨이 (추천)
```powershell
# 수신 전용 모드
.\run_gateway.ps1

# 송수신 양방향 모드
.\run_gateway.ps1 -Remote "192.168.1.100"

# 또는 직접 실행
python midi_gateway.py --port 5004 --remote 192.168.1.100
```

### MIDI 송신만
```bash
python midi_sender.py --host 192.168.1.100 --port 5004
```

### MIDI 수신만
```bash
python midi_receiver.py --port 5004
```

### 테스트
```bash
python test_rtp_midi.py
```

## 프로젝트 구조

```
midi-ex/
├── README.md                 # 프로젝트 문서
├── GUIDE.md                  # 상세 사용 가이드
├── GATEWAY_GUIDE.md          # 게이트웨이 가이드
├── PROJECT_SUMMARY.md        # 프로젝트 요약
├── requirements.txt          # Python 의존성
├── rtp_midi/                 # RTP-MIDI 핵심 모듈
│   ├── __init__.py
│   ├── protocol.py          # RTP-MIDI 프로토콜 구현
│   ├── packet.py            # RTP 패킷 파싱/생성
│   └── session.py           # 세션 관리
├── midi_gateway.py          # ⭐ 양방향 게이트웨이 (추천)
├── midi_sender.py           # MIDI 송신 프로그램
├── midi_receiver.py         # MIDI 수신 프로그램
├── test_rtp_midi.py         # 테스트 코드
└── example_simple.py        # 간단한 예제
```

## 기술 스택

- **프로토콜**: RTP-MIDI (RFC 4695)
- **전송**: UDP/Multicast
- **MIDI API**: python-rtmidi (Windows MIDI Services 호환)
- **언어**: Python 3.x

## 참고 자료

- [RFC 4695 - RTP Payload Format for MIDI](https://datatracker.ietf.org/doc/html/rfc4695)
- [Windows MIDI Services](https://devblogs.microsoft.com/windows-music-dev/)
- [RTP-MIDI Wikipedia](https://en.wikipedia.org/wiki/RTP-MIDI)

## 문서

- **GUIDE.md**: 상세한 사용 가이드 및 문제 해결
- **GATEWAY_GUIDE.md**: 양방향 게이트웨이 사용 가이드
- **PROJECT_SUMMARY.md**: 프로젝트 기술 요약 및 구조

## 라이선스

MIT License

---

**개발자**: 온페 (OnPe)  
**개발 환경**: Windows 11  
**프로젝트 위치**: `c:\DevAT\midi-ex`
