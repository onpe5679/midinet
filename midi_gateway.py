"""
MIDI 양방향 게이트웨이
로컬 MIDI 포트 ↔ RTP-MIDI 네트워크 양방향 브릿지
실시간 모니터링 기능 포함
"""

import argparse
import sys
import time
import threading
from datetime import datetime
from typing import Optional, List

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


class MIDIGateway:
    """양방향 MIDI 게이트웨이"""
    
    def __init__(self, 
                 local_port: int = 5004,
                 remote_host: Optional[str] = None,
                 remote_port: int = 5004,
                 midi_in_port: Optional[int] = None,
                 midi_out_port: Optional[int] = None):
        
        self.local_port = local_port
        self.remote_host = remote_host
        self.remote_port = remote_port
        self.midi_in_port_index = midi_in_port
        self.midi_out_port_index = midi_out_port
        
        # RTP-MIDI 프로토콜 (송신용)
        self.rtp_sender: Optional[RTPMIDIProtocol] = None
        # RTP-MIDI 프로토콜 (수신용)
        self.rtp_receiver = RTPMIDIProtocol(session_name="MIDIGateway-RX")
        
        # MIDI 포트
        self.midi_in = rtmidi.MidiIn()
        self.midi_out = rtmidi.MidiOut()
        
        # 상태
        self.running = False
        self.start_time = None
        
        # 통계
        self.stats_lock = threading.Lock()
        self.stats = {
            'midi_in_count': 0,
            'midi_out_count': 0,
            'network_tx_count': 0,
            'network_rx_count': 0,
            'network_tx_bytes': 0,
            'network_rx_bytes': 0,
            'last_midi_in': None,
            'last_midi_out': None,
            'last_network_tx': None,
            'last_network_rx': None,
        }
        
        # 피어 목록 (연결된 원격 호스트)
        self.peers: List[tuple] = []
        
        # MIDI 포트 이름
        self.midi_in_port_name = ""
        self.midi_out_port_name = ""
        self.network_info = ""
    
    def list_midi_ports(self):
        """MIDI 포트 목록 표시"""
        in_ports = self.midi_in.get_ports()
        out_ports = self.midi_out.get_ports()
        
        print(f"\n{Fore.CYAN}=== 사용 가능한 MIDI 포트 ==={Style.RESET_ALL if HAS_COLOR else ''}")
        
        print(f"\n{Fore.YELLOW}[입력 포트]{Style.RESET_ALL if HAS_COLOR else ''}")
        if in_ports:
            for i, port_name in enumerate(in_ports):
                print(f"  [{i}] {port_name}")
        else:
            print("  (없음)")
        
        print(f"\n{Fore.YELLOW}[출력 포트]{Style.RESET_ALL if HAS_COLOR else ''}")
        if out_ports:
            for i, port_name in enumerate(out_ports):
                print(f"  [{i}] {port_name}")
        else:
            print("  (없음)")
        
        print()
        return in_ports, out_ports
    
    def select_midi_ports(self) -> tuple:
        """MIDI 포트 선택"""
        in_ports, out_ports = self.list_midi_ports()
        
        # 입력 포트 선택
        if self.midi_in_port_index is not None:
            in_idx = self.midi_in_port_index
        elif in_ports:
            while True:
                try:
                    choice = input("MIDI 입력 포트 선택 (번호 입력, 없으면 Enter): ").strip()
                    if not choice:
                        in_idx = -1
                        break
                    in_idx = int(choice)
                    if 0 <= in_idx < len(in_ports):
                        break
                    print(f"0부터 {len(in_ports)-1} 사이의 번호를 입력하세요.")
                except ValueError:
                    print("올바른 숫자를 입력하세요.")
                except KeyboardInterrupt:
                    return -1, -1
        else:
            in_idx = -1
        
        # 출력 포트 선택
        if self.midi_out_port_index is not None:
            out_idx = self.midi_out_port_index
        elif out_ports:
            while True:
                try:
                    choice = input("MIDI 출력 포트 선택 (번호 입력, 없으면 Enter): ").strip()
                    if not choice:
                        out_idx = -1
                        break
                    out_idx = int(choice)
                    if 0 <= out_idx < len(out_ports):
                        break
                    print(f"0부터 {len(out_ports)-1} 사이의 번호를 입력하세요.")
                except ValueError:
                    print("올바른 숫자를 입력하세요.")
                except KeyboardInterrupt:
                    return -1, -1
        else:
            out_idx = -1
        
        return in_idx, out_idx
    
    def on_midi_input(self, event, data=None):
        """MIDI 입력 콜백 (로컬 → 네트워크)"""
        message, deltatime = event
        
        if not message:
            return
        
        try:
            midi_bytes = bytes(message)
            
            # 네트워크로 전송
            if self.rtp_sender:
                self.rtp_sender.send_midi(midi_bytes)
                
                with self.stats_lock:
                    self.stats['midi_in_count'] += 1
                    self.stats['network_tx_count'] += 1
                    self.stats['last_midi_in'] = time.time()
                    self.stats['last_network_tx'] = time.time()
            
            self._print_midi_message("IN→NET", midi_bytes, Fore.GREEN, self.midi_in_port_name, self.network_info)
        
        except Exception as e:
            print(f"{Fore.RED}[오류] MIDI 입력 처리: {e}{Style.RESET_ALL if HAS_COLOR else ''}")
    
    def on_network_received(self, midi_bytes: bytes):
        """네트워크 수신 콜백 (네트워크 → 로컬)"""
        try:
            # MIDI 출력으로 전송
            if self.midi_out and hasattr(self, 'midi_out_opened') and self.midi_out_opened:
                message = list(midi_bytes)
                self.midi_out.send_message(message)
                
                with self.stats_lock:
                    self.stats['network_rx_count'] += 1
                    self.stats['midi_out_count'] += 1
                    self.stats['last_network_rx'] = time.time()
                    self.stats['last_midi_out'] = time.time()
            
            self._print_midi_message("NET→OUT", midi_bytes, Fore.CYAN, self.network_info, self.midi_out_port_name)
        
        except Exception as e:
            print(f"{Fore.RED}[오류] 네트워크 수신 처리: {e}{Style.RESET_ALL if HAS_COLOR else ''}")
    
    def _print_midi_message(self, direction: str, midi_bytes: bytes, color, from_port: str = "", to_port: str = ""):
        """MIDI 메시지 출력"""
        if not midi_bytes:
            return
        
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        status = midi_bytes[0]
        msg_type = status & 0xF0
        channel = (status & 0x0F) + 1
        
        # 포트 정보 표시
        if from_port and to_port:
            port_info = f"[{from_port}] → [{to_port}]"
        elif from_port:
            port_info = f"[{from_port}]"
        else:
            port_info = ""
        
        # 메시지 타입별 포맷팅
        if msg_type == NOTE_ON and len(midi_bytes) >= 3:
            note = midi_bytes[1]
            velocity = midi_bytes[2]
            if velocity > 0:
                msg = f"Note ON  Ch:{channel:2d} Note:{note:3d} Vel:{velocity:3d}"
            else:
                msg = f"Note OFF Ch:{channel:2d} Note:{note:3d}"
        
        elif msg_type == NOTE_OFF and len(midi_bytes) >= 3:
            note = midi_bytes[1]
            msg = f"Note OFF Ch:{channel:2d} Note:{note:3d}"
        
        elif msg_type == CONTROL_CHANGE and len(midi_bytes) >= 3:
            cc = midi_bytes[1]
            value = midi_bytes[2]
            msg = f"CC       Ch:{channel:2d} CC:{cc:3d}  Val:{value:3d}"
        
        else:
            hex_str = ' '.join(f'{b:02X}' for b in midi_bytes)
            msg = f"MIDI     {hex_str}"
        
        print(f"{color}[{timestamp}] {port_info:45s} | {msg}{Style.RESET_ALL if HAS_COLOR else ''}")
    
    def start(self):
        """게이트웨이 시작"""
        in_ports, out_ports = self.midi_in.get_ports(), self.midi_out.get_ports()
        
        # MIDI 포트 선택
        in_idx, out_idx = self.select_midi_ports()
        
        if in_idx < 0 and out_idx < 0:
            print(f"{Fore.YELLOW}경고: MIDI 포트가 선택되지 않았습니다. 네트워크 전용 모드로 실행합니다.{Style.RESET_ALL if HAS_COLOR else ''}")
        
        # MIDI 입력 열기
        self.midi_in_opened = False
        if in_idx >= 0:
            self.midi_in.open_port(in_idx)
            self.midi_in.set_callback(self.on_midi_input)
            self.midi_in_opened = True
            self.midi_in_port_name = in_ports[in_idx]
            print(f"{Fore.GREEN}✓ MIDI 입력: {in_ports[in_idx]}{Style.RESET_ALL if HAS_COLOR else ''}")
        
        # MIDI 출력 열기
        self.midi_out_opened = False
        if out_idx >= 0:
            self.midi_out.open_port(out_idx)
            self.midi_out_opened = True
            self.midi_out_port_name = out_ports[out_idx]
            print(f"{Fore.GREEN}✓ MIDI 출력: {out_ports[out_idx]}{Style.RESET_ALL if HAS_COLOR else ''}")
        
        # RTP-MIDI 수신 시작
        self.rtp_receiver.on_midi_received = self.on_network_received
        self.rtp_receiver.start_receiver(self.local_port, "0.0.0.0")
        print(f"{Fore.GREEN}✓ 네트워크 수신: 0.0.0.0:{self.local_port}{Style.RESET_ALL if HAS_COLOR else ''}")
        
        # RTP-MIDI 송신 시작 (원격 호스트가 지정된 경우)
        if self.remote_host:
            self.rtp_sender = RTPMIDIProtocol(session_name="MIDIGateway-TX")
            self.rtp_sender.start_sender(self.remote_host, self.remote_port)
            self.peers.append((self.remote_host, self.remote_port))
            self.network_info = f"{self.remote_host}:{self.remote_port}"
            print(f"{Fore.GREEN}✓ 네트워크 송신: {self.remote_host}:{self.remote_port}{Style.RESET_ALL if HAS_COLOR else ''}")
        
        self.running = True
        self.start_time = time.time()
        
        # 상태 출력
        self._print_header()
        
        # 모니터링 스레드 시작
        monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        monitor_thread.start()
        
        # 메인 루프
        try:
            print(f"\n{Fore.YELLOW}게이트웨이 실행 중... (Ctrl+C로 종료){Style.RESET_ALL if HAS_COLOR else ''}\n")
            while self.running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print(f"\n\n{Fore.YELLOW}종료 신호 수신...{Style.RESET_ALL if HAS_COLOR else ''}")
        finally:
            self.stop()
    
    def _print_header(self):
        """헤더 출력"""
        print(f"\n{Fore.CYAN}{'='*80}{Style.RESET_ALL if HAS_COLOR else ''}")
        print(f"{Fore.CYAN}  MIDI 양방향 게이트웨이 시작{Style.RESET_ALL if HAS_COLOR else ''}")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL if HAS_COLOR else ''}")
        print(f"{Fore.WHITE}  수신 포트: {self.local_port}{Style.RESET_ALL if HAS_COLOR else ''}")
        if self.remote_host:
            print(f"{Fore.WHITE}  송신 대상: {self.remote_host}:{self.remote_port}{Style.RESET_ALL if HAS_COLOR else ''}")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL if HAS_COLOR else ''}\n")
    
    def _monitor_loop(self):
        """모니터링 루프 (5초마다 통계 출력)"""
        last_stats_time = time.time()
        
        while self.running:
            time.sleep(1)
            
            # 5초마다 통계 출력
            if time.time() - last_stats_time >= 5:
                self._print_stats()
                last_stats_time = time.time()
    
    def _print_stats(self):
        """통계 출력"""
        with self.stats_lock:
            uptime = time.time() - self.start_time if self.start_time else 0
            
            # RTP 통계 가져오기
            rtp_rx_stats = self.rtp_receiver.get_stats()
            rtp_tx_stats = self.rtp_sender.get_stats() if self.rtp_sender else {}
            
            print(f"\n{Back.BLUE}{Fore.WHITE}{'[ 통계 ]':^80}{Style.RESET_ALL if HAS_COLOR else ''}")
            print(f"{Fore.YELLOW}실행 시간: {uptime:.1f}초{Style.RESET_ALL if HAS_COLOR else ''}")
            print(f"{Fore.GREEN}MIDI 입력 → 네트워크: {self.stats['midi_in_count']} 메시지{Style.RESET_ALL if HAS_COLOR else ''}")
            print(f"{Fore.CYAN}네트워크 → MIDI 출력: {self.stats['midi_out_count']} 메시지{Style.RESET_ALL if HAS_COLOR else ''}")
            print(f"{Fore.WHITE}네트워크 송신: {rtp_tx_stats.get('packets_sent', 0)} 패킷, {rtp_tx_stats.get('bytes_sent', 0)} bytes{Style.RESET_ALL if HAS_COLOR else ''}")
            print(f"{Fore.WHITE}네트워크 수신: {rtp_rx_stats.get('packets_received', 0)} 패킷, {rtp_rx_stats.get('bytes_received', 0)} bytes{Style.RESET_ALL if HAS_COLOR else ''}")
            
            if rtp_rx_stats.get('remote_address'):
                addr = rtp_rx_stats['remote_address']
                print(f"{Fore.MAGENTA}연결된 피어: {addr[0]}:{addr[1]}{Style.RESET_ALL if HAS_COLOR else ''}")
            
            print(f"{Fore.BLUE}{'─'*80}{Style.RESET_ALL if HAS_COLOR else ''}\n")
    
    def stop(self):
        """게이트웨이 중지"""
        self.running = False
        
        if self.midi_in_opened:
            self.midi_in.close_port()
        
        if self.midi_out_opened:
            self.midi_out.close_port()
        
        if self.rtp_receiver:
            self.rtp_receiver.stop()
        
        if self.rtp_sender:
            self.rtp_sender.stop()
        
        # 최종 통계 출력
        print(f"\n{Fore.CYAN}{'='*80}{Style.RESET_ALL if HAS_COLOR else ''}")
        print(f"{Fore.CYAN}  최종 통계{Style.RESET_ALL if HAS_COLOR else ''}")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL if HAS_COLOR else ''}")
        
        with self.stats_lock:
            uptime = time.time() - self.start_time if self.start_time else 0
            print(f"{Fore.YELLOW}총 실행 시간: {uptime:.1f}초{Style.RESET_ALL if HAS_COLOR else ''}")
            print(f"{Fore.GREEN}MIDI 입력 총 메시지: {self.stats['midi_in_count']}{Style.RESET_ALL if HAS_COLOR else ''}")
            print(f"{Fore.CYAN}MIDI 출력 총 메시지: {self.stats['midi_out_count']}{Style.RESET_ALL if HAS_COLOR else ''}")
        
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL if HAS_COLOR else ''}\n")


def main():
    parser = argparse.ArgumentParser(
        description="MIDI 양방향 게이트웨이 - 로컬 MIDI ↔ RTP-MIDI 네트워크 브릿지",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예제:
  # 수신만 (다른 곳에서 연결 대기)
  %(prog)s --port 5004

  # 송수신 양방향 (특정 호스트로 송신)
  %(prog)s --port 5004 --remote 192.168.1.100

  # MIDI 포트 자동 선택
  %(prog)s --port 5004 --remote 192.168.1.100 --midi-in 0 --midi-out 0
        """
    )
    
    parser.add_argument(
        '--port',
        type=int,
        default=5004,
        help='로컬 수신 포트 (기본값: 5004)'
    )
    
    parser.add_argument(
        '--remote',
        help='원격 호스트 IP (송신 대상, 선택사항)'
    )
    
    parser.add_argument(
        '--remote-port',
        type=int,
        default=5004,
        help='원격 포트 (기본값: 5004)'
    )
    
    parser.add_argument(
        '--midi-in',
        type=int,
        default=None,
        help='MIDI 입력 포트 인덱스'
    )
    
    parser.add_argument(
        '--midi-out',
        type=int,
        default=None,
        help='MIDI 출력 포트 인덱스'
    )
    
    args = parser.parse_args()
    
    # 게이트웨이 시작
    gateway = MIDIGateway(
        local_port=args.port,
        remote_host=args.remote,
        remote_port=args.remote_port,
        midi_in_port=args.midi_in,
        midi_out_port=args.midi_out
    )
    
    gateway.start()


if __name__ == '__main__':
    main()
