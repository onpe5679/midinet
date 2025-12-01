# MIDI Gateway - Network MIDI Bridge

RTP-MIDI 네트워크를 통한 양방향 MIDI 게이트웨이

## 주요 기능

- ✅ **내장 가상 MIDI 포트** - loopMIDI 불필요, 자동 생성
- ✅ **Network-Only Relay** - 간단하고 명확한 메시지 흐름
- ✅ **무한루프 방지** - 네트워크 에코 자동 감지 및 차단
- ✅ **양방향 통신** - RTP-MIDI 프로토콜 기반
- ✅ **실시간 모니터링** - 메시지 흐름 및 통계 표시

## 시스템 요구사항

### Windows
- Windows 10/11
- Python 3.7+
- **teVirtualMIDI driver** (필수)
  - 다운로드: https://www.tobias-erichsen.de/software/virtualmidi.html
  - 설치 후 재시작 필요

## 설치

```bash
# 1. 저장소 클론
git clone <repository-url>
cd midi-ex

# 2. 의존성 설치
pip install -r requirements.txt

# 3. teVirtualMIDI 드라이버 설치
# 위 링크에서 다운로드 및 설치
```

## 빠른 시작

### 메인 컴퓨터 (DAW + StreamDeck)
```bash
python midi_gateway.py --remote <서브컴IP>
```

### 서브 컴퓨터 (StreamDeck만)
```bash
python midi_gateway.py --remote <메인컴IP>
```

## 사용 방법

### 가상 포트 연결

Gateway를 실행하면 자동으로 두 개의 가상 MIDI 포트가 생성됩니다:

- **MIDI Gateway In** - 로컬 앱에서 네트워크로 전송
- **MIDI Gateway Out** - 네트워크에서 로컬 앱으로 수신

### StreamDeck 설정

StreamDeck의 MIDI Plugin 설정:
- **Output** → "MIDI Gateway In"
- **Input** ← "MIDI Gateway Out"

### DAW 설정 (Studio One 예시)

Studio One MIDI 설정:
- **Input Device** ← "MIDI Gateway Out"
- **Output Device** → "MIDI Gateway In"

## 아키텍처

### Network-Only Relay 방식

```
메인컴:
StreamDeck → [Gateway In] → Network → [Gateway Out] → DAW
DAW → [Gateway In] → Network → [Gateway Out] → StreamDeck

서브컴:
StreamDeck → [Gateway In] → Network → [Gateway Out] → StreamDeck
```

**핵심 원칙:**
- Virtual In 포트 → 네트워크로만 전송
- 네트워크 수신 → Virtual Out 포트로만 출력
- 로컬 루프 허용, 네트워크 에코만 차단

### 루프 방지 메커니즘

- **단일 네트워크 에코 캐시** - 네트워크로 보낸/받은 메시지 추적
- **TTL 기반 감지** - 기본 0.5초 (조정 가능)
- **자동 캐시 정리** - 메모리 효율적

## CLI 옵션

```bash
python midi_gateway.py [옵션]

옵션:
  --port PORT           로컬 UDP 포트 (기본: 5004)
  --remote HOST         원격 호스트 IP (양방향 모드)
  --remote-port PORT    원격 UDP 포트 (기본: 5004)
  --echo-ttl SECONDS    에코 감지 시간 (기본: 0.5)
  -h, --help            도움말 표시
```

### 사용 예시

```bash
# 수신 전용 모드 (네트워크 메시지만 수신)
python midi_gateway.py

# 양방향 모드 (송수신)
python midi_gateway.py --remote 192.168.1.100

# 커스텀 포트 사용
python midi_gateway.py --remote 192.168.1.100 --port 5005

# 에코 감지 시간 조정 (빠른 반복 메시지 처리)
python midi_gateway.py --remote 192.168.1.100 --echo-ttl 0.2
```

## 문제 해결

### "teVirtualMIDI 드라이버를 사용할 수 없습니다"

**원인:** teVirtualMIDI 드라이버 미설치

**해결:**
1. https://www.tobias-erichsen.de/software/virtualmidi.html 에서 다운로드
2. teVirtualMIDIDriver.exe 설치
3. 컴퓨터 재시작
4. Gateway 다시 실행

### "가상 포트 생성 실패: Port already exists"

**원인:** 다른 Gateway 인스턴스가 이미 실행 중

**해결:**
1. 실행 중인 다른 Gateway 프로세스 종료
2. 작업 관리자에서 python.exe 프로세스 확인
3. Gateway 다시 실행

### 메시지가 전송되지 않음

**확인 사항:**
1. 양쪽 컴퓨터에서 Gateway 실행 중인지 확인
2. 방화벽에서 UDP 포트 5004 허용되어 있는지 확인
3. 네트워크 연결 상태 확인
4. StreamDeck/DAW가 올바른 가상 포트에 연결되어 있는지 확인

### 무한 루프 발생

**통계 확인:**
- `Echo Loops Prevented` 카운터 모니터링
- 100개 이상이면 네트워크 설정 문제

**해결:**
- `--echo-ttl` 값 조정 (예: `--echo-ttl 0.3`)
- 네트워크 브로드캐스트 설정 확인

## 프로젝트 구조

```
midi-ex/
├── midi_gateway.py       # 메인 게이트웨이
├── virtual_midi.py       # 가상 MIDI 포트 래퍼
├── rtp_midi/             # RTP-MIDI 프로토콜
│   ├── __init__.py
│   ├── protocol.py       # RTP-MIDI 프로토콜 구현
│   ├── packet.py         # 패킷 처리
│   └── session.py        # 세션 관리
├── requirements.txt      # 의존성
└── README.md            # 이 파일
```

## 변경 이력

### v2.0.0 (Hybrid Refactor)

**주요 변경사항:**
- loopMIDI 완전 대체 - 내장 가상 포트
- Network-Only Relay 아키텍처
- 단일 네트워크 에코 캐시로 간소화
- 물리 MIDI 포트 지원 제거
- CLI 인터페이스 단순화

**Breaking Changes:**
- `--virtual`, `--name` 옵션 제거 (항상 가상 포트 사용)
- `--midi-in`, `--midi-out` 옵션 제거 (물리 포트 미지원)
- 고정 포트 이름: "MIDI Gateway In/Out"

## 라이선스

MIT License

## 기여

Issue 및 Pull Request 환영합니다!

## 지원

문제가 발생하면 Issue를 등록해주세요.
