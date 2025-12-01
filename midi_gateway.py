"""
MIDI 양방향 게이트웨이
로컬 MIDI 포트 (물리/가상) ↔ RTP-MIDI 네트워크 양방향 브릿지
루프 방지 및 가상 포트 생성 기능 포함
"""

import argparse
import sys
import time
import threading
import hashlib
from datetime import datetime
from typing import Optional, List, Set, Dict

try:
    import rtmidi
    from rtmidi.midiconstants import NOTE_ON, NOTE_OFF, CONTROL_CHANGE
except ImportError:
    print("오류: python-rtmidi가 설치되지 않았습니다.")
    print("설치: pip install python-rtmidi")
    sys.exit(1)

try:
    from colorama import init, Fore, Style, Back
    init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False

from rtp_midi import RTPMIDIProtocol
from virtual_midi import VirtualMIDIPort, check_virtual_midi_support

class MIDIGateway:
    """양방향 MIDI 게이트웨이 (가상 포트 및 루프 방지 지원)"""
    
    def __init__(self, 
                 local_port: int = 5004,
                 remote_host: Optional[str] = None,
                 remote_port: int = 5004,
                 midi_in_port: Optional[int] = None,
                 midi_out_port: Optional[int] = None,
                 use_virtual: bool = False,
                 virtual_name: str = "MIDIGateway"):
        
        self.local_port = local_port
        self.remote_host = remote_host
        self.remote_port = remote_port
        
        # 가상 포트 설정
        self.use_virtual = use_virtual
        self.virtual_name = virtual_name
        self.virtual_in: Optional[VirtualMIDIPort] = None
        self.virtual_out: Optional[VirtualMIDIPort] = None
        
        # 물리 포트 설정
        self.midi_in_port_index = midi_in_port
        self.midi_out_port_index = midi_out_port
        self.midi_in = rtmidi.MidiIn()
        self.midi_out = rtmidi.MidiOut()
        
        # RTP-MIDI 프로토콜
        self.rtp_sender: Optional[RTPMIDIProtocol] = None
        self.rtp_receiver = RTPMIDIProtocol(session_name=f"{virtual_name}-RX")
        
        # 상태
        self.running = False
        self.start_time = None
        
        # 루프 방지 캐시 (메시지 해시 + 타임스탬프)
        self.sent_to_network_cache: Dict[str, float] = {}
        self.sent_to_local_cache: Dict[str, float] = {}
        self.cache_lock = threading.Lock()
        self.CACHE_TTL = 0.5  # 0.5초 동안 에코/루프백 감지

        # 통계
        self.stats_lock = threading.Lock()
        self.stats = {
            'midi_in_count': 0,
            'midi_out_count': 0,
            'network_tx_count': 0,
            'network_rx_count': 0,
            'dropped_loops': 0
        }
        
        self.midi_in_port_name = "Virtual In" if use_virtual else ""
        self.midi_out_port_name = "Virtual Out" if use_virtual else ""
        self.network_info = ""

    def _get_message_hash(self, midi_bytes: bytes) -> str:
        """메시지 해시 생성"""
        return hashlib.md5(midi_bytes).hexdigest()

    def _check_and_update_cache(self, cache: Dict[str, float], midi_bytes: bytes, check_only: bool = False) -> bool:
        """
        캐시 확인 및 업데이트
        check_only=True: 캐시에 있는지 확인만 함 (있으면 True 반환 -> 루프임)
        check_only=False: 캐시에 추가함 (나중에 들어올 에코를 대비)
        """
        msg_hash = self._get_message_hash(midi_bytes)
        now = time.time()
        
        with self.cache_lock:
            # 만료된 캐시 정리
            expired = [k for k, v in cache.items() if now - v > self.CACHE_TTL]
            for k in expired:
                del cache[k]
            
            if check_only:
                # 확인 모드: 캐시에 있으면 True (루프/에코 감지됨)
                if msg_hash in cache:
                    # 한번 감지된건 지워주는게 좋을까? 
                    # 에코가 여러번 올 수도 있지만, 보통 한번 옴.
                    # 일단 유지 (TTL로 만료)
                    return True
                return False
            else:
                # 등록 모드: 캐시에 추가
                cache[msg_hash] = now
                return False

    def on_midi_input(self, event, data=None):
        """물리 MIDI 입력 콜백"""
        message, _ = event
        if message:
            self.process_midi_input(bytes(message), source_name=self.midi_in_port_name)

    def on_virtual_input(self, midi_bytes: bytes):
        """가상 MIDI 입력 콜백"""
        self.process_midi_input(midi_bytes, source_name=f"{self.virtual_name} In")

    def process_midi_input(self, midi_bytes: bytes, source_name: str):
        """MIDI 입력 처리 (로컬 -> 네트워크)"""
        if not midi_bytes:
            return

        # 1. 로컬 루프백 체크
        # 우리가 최근에 로컬로 출력한 메시지가 다시 들어온 것인지 확인
        if self._check_and_update_cache(self.sent_to_local_cache, midi_bytes, check_only=True):
            with self.stats_lock:
                self.stats['dropped_loops'] += 1
            return

        try:
            # 2. 네트워크로 전송
            if self.rtp_sender:
                self.rtp_sender.send_midi(midi_bytes)
                
                # 3. 네트워크 에코 대비: "내가 네트워크로 보냈다"고 기록
                self._check_and_update_cache(self.sent_to_network_cache, midi_bytes, check_only=False)
                
                with self.stats_lock:
                    self.stats['midi_in_count'] += 1
                    self.stats['network_tx_count'] += 1
            
            self._print_midi_message("LOC→NET", midi_bytes, Fore.GREEN, source_name, self.network_info)
        
        except Exception as e:
            print(f"{Fore.RED}[오류] MIDI 입력 처리: {e}{Style.RESET_ALL if HAS_COLOR else ''}")

    def on_network_received(self, midi_bytes: bytes):
        """네트워크 수신 콜백 (네트워크 -> 로컬)"""
        
        # 1. 네트워크 에코 체크
        # 우리가 최근에 네트워크로 보낸 메시지가 반사되어 돌아온 것인지 확인
        if self._check_and_update_cache(self.sent_to_network_cache, midi_bytes, check_only=True):
            with self.stats_lock:
                self.stats['dropped_loops'] += 1
            return

        try:
            # 2. 로컬로 출력
            if not self.use_virtual and self.midi_out_opened:
                self.midi_out.send_message(list(midi_bytes))
            
            if self.use_virtual and self.virtual_out:
                self.virtual_out.send_message(midi_bytes)
            
            # 3. 로컬 루프백 대비: "내가 로컬로 보냈다"고 기록
            self._check_and_update_cache(self.sent_to_local_cache, midi_bytes, check_only=False)
                
            with self.stats_lock:
                self.stats['network_rx_count'] += 1
                self.stats['midi_out_count'] += 1
            
            target_name = f"{self.virtual_name} Out" if self.use_virtual else self.midi_out_port_name
            self._print_midi_message("NET→LOC", midi_bytes, Fore.CYAN, self.network_info, target_name)
        
        except Exception as e:
            print(f"{Fore.RED}[오류] 네트워크 수신 처리: {e}{Style.RESET_ALL if HAS_COLOR else ''}")

    def _print_midi_message(self, direction: str, midi_bytes: bytes, color, from_port: str = "", to_port: str = ""):
        """MIDI 메시지 출력"""
        if not midi_bytes: return
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        status = midi_bytes[0]
        msg_type = status & 0xF0
        channel = (status & 0x0F) + 1
        
        port_info = f"[{from_port}] → [{to_port}]" if from_port and to_port else f"[{from_port}]"
        
        if msg_type == NOTE_ON and len(midi_bytes) >= 3:
            note, vel = midi_bytes[1], midi_bytes[2]
            msg = f"Note ON  Ch:{channel:2d} Note:{note:3d} Vel:{vel:3d}" if vel > 0 else f"Note OFF Ch:{channel:2d} Note:{note:3d}"
        elif msg_type == NOTE_OFF and len(midi_bytes) >= 3:
            msg = f"Note OFF Ch:{channel:2d} Note:{midi_bytes[1]:3d}"
        elif msg_type == CONTROL_CHANGE and len(midi_bytes) >= 3:
            msg = f"CC       Ch:{channel:2d} CC:{midi_bytes[1]:3d}  Val:{midi_bytes[2]:3d}"
        else:
            msg = f"MIDI     {' '.join(f'{b:02X}' for b in midi_bytes)}"
        
        print(f"{color}[{timestamp}] {port_info:45s} | {msg}{Style.RESET_ALL if HAS_COLOR else ''}")

    def start(self):
        """게이트웨이 시작"""
        print(f"\n{Fore.CYAN}=== MIDI Gateway 시작 ==={Style.RESET_ALL if HAS_COLOR else ''}")

        # 1. 가상 포트 모드
        if self.use_virtual:
            if not check_virtual_midi_support():
                print(f"{Fore.RED}오류: 가상 MIDI 드라이버(teVirtualMIDI)를 사용할 수 없습니다.{Style.RESET_ALL if HAS_COLOR else ''}")
                return
                
            try:
                # Input 포트 생성 (우리가 읽을 포트)
                # 외부 앱(StreamDeck)은 여기로 보냄 -> "Gateway In"
                in_name = f"{self.virtual_name} In"
                self.virtual_in = VirtualMIDIPort(in_name, is_input=True)
                self.virtual_in.set_callback(self.on_virtual_input)
                self.virtual_in.open()
                print(f"{Fore.GREEN}[OK] 가상 입력 포트 생성됨: {in_name}{Style.RESET_ALL if HAS_COLOR else ''}")
                
                # Output 포트 생성 (우리가 쓸 포트)
                # 외부 앱(StudioOne)은 여기서 받음 -> "Gateway Out"
                out_name = f"{self.virtual_name} Out"
                self.virtual_out = VirtualMIDIPort(out_name, is_input=False)
                self.virtual_out.open()
                print(f"{Fore.GREEN}[OK] 가상 출력 포트 생성됨: {out_name}{Style.RESET_ALL if HAS_COLOR else ''}")
                
            except Exception as e:
                print(f"{Fore.RED}가상 포트 생성 실패: {e}{Style.RESET_ALL if HAS_COLOR else ''}")
                return

        # 2. 물리 포트 모드
        else:
            in_ports = self.midi_in.get_ports()
            out_ports = self.midi_out.get_ports()
            
            # 포트 선택 로직 (이전과 동일)
            in_idx = self.midi_in_port_index if self.midi_in_port_index is not None else -1
            out_idx = self.midi_out_port_index if self.midi_out_port_index is not None else -1
            
            if in_idx == -1 and out_idx == -1:
                # CLI 인자가 없으면 목록 보여주고 선택
                print("\n[입력 포트]")
                for i, p in enumerate(in_ports): print(f"  [{i}] {p}")
                print("\n[출력 포트]")
                for i, p in enumerate(out_ports): print(f"  [{i}] {p}")
                
                try:
                    i = input("\n입력 포트 번호 (Enter=없음): ")
                    in_idx = int(i) if i.strip() else -1
                    o = input("출력 포트 번호 (Enter=없음): ")
                    out_idx = int(o) if o.strip() else -1
                except: pass

            self.midi_in_opened = False
            if in_idx >= 0 and in_idx < len(in_ports):
                self.midi_in.open_port(in_idx)
                self.midi_in.set_callback(self.on_midi_input)
                self.midi_in_opened = True
                self.midi_in_port_name = in_ports[in_idx]
                print(f"{Fore.GREEN}[OK] 물리 입력: {self.midi_in_port_name}{Style.RESET_ALL if HAS_COLOR else ''}")

            self.midi_out_opened = False
            if out_idx >= 0 and out_idx < len(out_ports):
                self.midi_out.open_port(out_idx)
                self.midi_out_opened = True
                self.midi_out_port_name = out_ports[out_idx]
                print(f"{Fore.GREEN}[OK] 물리 출력: {self.midi_out_port_name}{Style.RESET_ALL if HAS_COLOR else ''}")

        # 3. 네트워크 시작
        self.rtp_receiver.on_midi_received = self.on_network_received
        self.rtp_receiver.start_receiver(self.local_port, "0.0.0.0")
        print(f"{Fore.GREEN}[OK] 네트워크 수신: 0.0.0.0:{self.local_port}{Style.RESET_ALL if HAS_COLOR else ''}")
        
        if self.remote_host:
            self.rtp_sender = RTPMIDIProtocol(session_name=f"{self.virtual_name}-TX")
            self.rtp_sender.start_sender(self.remote_host, self.remote_port)
            self.network_info = f"{self.remote_host}:{self.remote_port}"
            print(f"{Fore.GREEN}[OK] 네트워크 송신: {self.network_info}{Style.RESET_ALL if HAS_COLOR else ''}")

        self.running = True
        self.start_time = time.time()
        
        # 모니터링 스레드
        threading.Thread(target=self._monitor_loop, daemon=True).start()
        
        try:
            print(f"\n{Fore.YELLOW}실행 중... (Ctrl+C로 종료){Style.RESET_ALL if HAS_COLOR else ''}")
            while self.running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n종료 중...")
        finally:
            self.stop()

    def _monitor_loop(self):
        while self.running:
            time.sleep(5)
            self._print_stats()

    def _print_stats(self):
        with self.stats_lock:
            uptime = time.time() - self.start_time
            print(f"\n{Back.BLUE}{Fore.WHITE}[ 통계 - {uptime:.0f}초 ]{Style.RESET_ALL if HAS_COLOR else ''}")
            print(f"  Local -> Net : {self.stats['midi_in_count']}")
            print(f"  Net -> Local : {self.stats['midi_out_count']}")
            print(f"  Loop Dropped : {self.stats['dropped_loops']}")
            print(f"{Fore.BLUE}{'─'*40}{Style.RESET_ALL if HAS_COLOR else ''}\n")

    def stop(self):
        self.running = False
        if self.use_virtual:
            if self.virtual_in: self.virtual_in.close()
            if self.virtual_out: self.virtual_out.close()
        else:
            if hasattr(self, 'midi_in_opened') and self.midi_in_opened: self.midi_in.close_port()
            if hasattr(self, 'midi_out_opened') and self.midi_out_opened: self.midi_out.close_port()
            
        if self.rtp_receiver: self.rtp_receiver.stop()
        if self.rtp_sender: self.rtp_sender.stop()

def main():
    parser = argparse.ArgumentParser(description="MIDI Gateway with Virtual Ports")
    parser.add_argument('--port', type=int, default=5004, help='Local Port')
    parser.add_argument('--remote', help='Remote Host IP')
    parser.add_argument('--remote-port', type=int, default=5004, help='Remote Port')
    parser.add_argument('--midi-in', type=int, default=None)
    parser.add_argument('--midi-out', type=int, default=None)
    parser.add_argument('--virtual', action='store_true', help='Use Virtual MIDI Ports')
    parser.add_argument('--name', default='MIDIGateway', help='Virtual Port Base Name')
    
    args = parser.parse_args()
    
    gateway = MIDIGateway(
        local_port=args.port,
        remote_host=args.remote,
        remote_port=args.remote_port,
        midi_in_port=args.midi_in,
        midi_out_port=args.midi_out,
        use_virtual=args.virtual,
        virtual_name=args.name
    )
    gateway.start()

if __name__ == '__main__':
    main()
