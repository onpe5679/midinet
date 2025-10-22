# IP MIDI 전송 프로그램 사용 가이드

## 목차
1. [설치](#설치)
2. [기본 사용법](#기본-사용법)
3. [고급 사용법](#고급-사용법)
4. [테스트](#테스트)
5. [문제 해결](#문제-해결)

---

## 설치

### 1. Python 환경 확인
```powershell
python --version
# Python 3.8 이상 필요
```

### 2. 의존성 설치
```powershell
cd c:\DevAT\midi-ex
pip install -r requirements.txt
```

### 3. 설치 확인
```powershell
python -c "import rtmidi; print('rtmidi 설치 완료')"
```

---

## 기본 사용법

### 시나리오 1: 로컬 테스트 (같은 컴퓨터)

#### 1단계: 수신 프로그램 실행
```powershell
# 터미널 1
python midi_receiver.py --port 5004
```

프로그램이 실행되면 MIDI 출력 포트 목록이 표시됩니다:
```
=== 사용 가능한 MIDI 출력 포트 ===
  [0] Microsoft GS Wavetable Synth
  [1] loopMIDI Port
  [2] VirtualMIDI Port 1

MIDI 포트 선택 (번호 입력): 0
```

#### 2단계: 송신 프로그램 실행
```powershell
# 터미널 2
python midi_sender.py --host 127.0.0.1 --port 5004
```

MIDI 입력 포트를 선택하고, MIDI 컨트롤러나 DAW에서 MIDI를 전송하면 네트워크를 통해 수신됩니다.

---

### 시나리오 2: 네트워크를 통한 전송

#### 컴퓨터 A (송신측)
```powershell
python midi_sender.py --host 192.168.1.100 --port 5004
```

#### 컴퓨터 B (수신측, IP: 192.168.1.100)
```powershell
python midi_receiver.py --port 5004
```

---

### 시나리오 3: 간단한 예제 실행

```powershell
# 로컬 루프백 테스트 (MIDI 포트 불필요)
python example_simple.py loopback

# 송신 예제
python example_simple.py send

# 수신 예제 (다른 터미널에서)
python example_simple.py receive
```

---

## 고급 사용법

### 특정 MIDI 포트 자동 선택

```powershell
# MIDI 포트 목록 확인
python midi_sender.py --host 127.0.0.1 --port 5004

# 포트 0번 자동 선택
python midi_sender.py --host 127.0.0.1 --port 5004 --midi-port 0
```

### 특정 네트워크 인터페이스 바인딩

```powershell
# 특정 IP 주소로만 수신
python midi_receiver.py --bind 192.168.1.50 --port 5004
```

### 다중 세션 운영

```powershell
# 수신기 1 (포트 5004)
python midi_receiver.py --port 5004

# 수신기 2 (포트 5005)
python midi_receiver.py --port 5005

# 송신기 → 수신기 1
python midi_sender.py --host 192.168.1.100 --port 5004

# 송신기 → 수신기 2
python midi_sender.py --host 192.168.1.100 --port 5005
```

---

## 테스트

### 1. 프로토콜 테스트
```powershell
python test_rtp_midi.py
```

예상 출력:
```
============================================================
  RTP-MIDI 프로토콜 테스트 시작
============================================================

=== RTP 패킷 인코딩/디코딩 테스트 ===
인코딩된 패킷 크기: 15 bytes
원본: RTPPacket(seq=12345, ts=67890, ssrc=0xdeadbeef, payload_len=3)
디코딩: RTPPacket(seq=12345, ts=67890, ssrc=0xdeadbeef, payload_len=3)
✓ 패킷 인코딩/디코딩 성공

...

============================================================
  ✓ 모든 테스트 통과!
============================================================
```

### 2. 간단한 예제 테스트
```powershell
python example_simple.py loopback
```

---

## 문제 해결

### 문제 1: "python-rtmidi가 설치되지 않았습니다"

**해결:**
```powershell
pip install python-rtmidi
```

Windows에서 컴파일 오류가 발생하면:
```powershell
# Visual C++ Build Tools 설치 필요
# 또는 미리 컴파일된 wheel 사용
pip install python-rtmidi --only-binary :all:
```

---

### 문제 2: "사용 가능한 MIDI 포트가 없습니다"

**해결:**

1. **가상 MIDI 포트 설치**
   - [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) 다운로드 및 설치
   - loopMIDI 실행 후 가상 포트 생성

2. **Windows 내장 포트 사용**
   - "Microsoft GS Wavetable Synth"는 기본적으로 사용 가능

---

### 문제 3: 네트워크 연결 안됨

**확인 사항:**

1. **방화벽 설정**
   ```powershell
   # Windows 방화벽에서 Python 허용 확인
   # 또는 임시로 방화벽 규칙 추가
   netsh advfirewall firewall add rule name="RTP-MIDI" dir=in action=allow protocol=UDP localport=5004
   ```

2. **IP 주소 확인**
   ```powershell
   ipconfig
   # IPv4 주소 확인
   ```

3. **포트 사용 확인**
   ```powershell
   netstat -an | findstr :5004
   ```

---

### 문제 4: 지연(Latency) 발생

**최적화 방법:**

1. **유선 네트워크 사용** (Wi-Fi보다 안정적)
2. **QoS 설정** (라우터에서 UDP 우선순위 설정)
3. **버퍼 크기 조정** (코드 수정 필요)

---

## 성능 팁

### 1. 저지연 네트워크 환경
- 기가비트 이더넷 사용
- 스위치 직접 연결 (라우터 홉 최소화)
- QoS 활성화

### 2. 시스템 최적화
- 백그라운드 프로세스 최소화
- 전원 관리 "고성능" 모드
- 네트워크 어댑터 드라이버 최신 버전

### 3. MIDI 설정
- 불필요한 MIDI 메시지 필터링
- SysEx 메시지 주의 (큰 데이터)

---

## 추가 리소스

- **RFC 4695**: https://datatracker.ietf.org/doc/html/rfc4695
- **Windows MIDI Services**: https://devblogs.microsoft.com/windows-music-dev/
- **python-rtmidi 문서**: https://spotlightkid.github.io/python-rtmidi/

---

## 라이선스

MIT License - 자유롭게 사용, 수정, 배포 가능합니다.
