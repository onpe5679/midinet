"""
MIDI 수신 프로그램
RTP-MIDI 네트워크 패킷을 수신하여 Windows MIDI 출력으로 전송
"""

import argparse
import sys
import time
import signal
from typing import Optional

try:
    import rtmidi
    from rtmidi.midiconstants import NOTE_ON, NOTE_OFF, CONTROL_CHANGE
except ImportError:
    print("오류: python-rtmidi가 설치되지 않았습니다.")
    print("설치: pip install python-rtmidi")
    sys.exit(1)

try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False

from rtp_midi import RTPMIDIProtocol


class MIDIReceiver:
    """MIDI 수신 클래스"""
    
    def __init__(self, port: int = 5004, midi_port: Optional[int] = None, 
                 bind_address: str = "0.0.0.0"):
        self.port = port
        self.bind_address = bind_address
        self.midi_port_index = midi_port
        
        # RTP-MIDI 프로토콜 초기화
        self.rtp_midi = RTPMIDIProtocol(session_name="MIDIReceiver")
        
        # MIDI 출력 초기화
        self.midi_out = rtmidi.MidiOut()
        self.running = False
    
    def list_midi_ports(self):
        """사용 가능한 MIDI 포트 목록 출력"""
        ports = self.midi_out.get_ports()
        
        if not ports:
            print("사용 가능한 MIDI 출력 포트가 없습니다.")
            return []
        
        print("\n=== 사용 가능한 MIDI 출력 포트 ===")
        for i, port_name in enumerate(ports):
            print(f"  [{i}] {port_name}")
        print()
        
        return ports
    
    def select_midi_port(self) -> int:
        """MIDI 포트 선택"""
        ports = self.list_midi_ports()
        
        if not ports:
            return -1
        
        if self.midi_port_index is not None:
            if 0 <= self.midi_port_index < len(ports):
                return self.midi_port_index
            else:
                print(f"오류: 포트 인덱스 {self.midi_port_index}가 유효하지 않습니다.")
                return -1
        
        # 사용자 입력
        while True:
            try:
                choice = input("MIDI 포트 선택 (번호 입력): ").strip()
                port_idx = int(choice)
                if 0 <= port_idx < len(ports):
                    return port_idx
                else:
                    print(f"0부터 {len(ports)-1} 사이의 번호를 입력하세요.")
            except ValueError:
                print("올바른 숫자를 입력하세요.")
            except KeyboardInterrupt:
                return -1
    
    def on_midi_received(self, midi_bytes: bytes):
        """RTP-MIDI 수신 콜백"""
        try:
            # MIDI 출력으로 전송
            message = list(midi_bytes)
            self.midi_out.send_message(message)
            
            # 메시지 출력
            self._print_midi_message(midi_bytes)
        
        except Exception as e:
            print(f"MIDI 출력 오류: {e}")
    
    def _print_midi_message(self, midi_bytes: bytes):
        """MIDI 메시지 출력"""
        if not midi_bytes:
            return
        
        status = midi_bytes[0]
        msg_type = status & 0xF0
        channel = (status & 0x0F) + 1
        
        # 메시지 타입별 출력
        if msg_type == NOTE_ON and len(midi_bytes) >= 3:
            note = midi_bytes[1]
            velocity = midi_bytes[2]
            if velocity > 0:
                msg = f"Note ON  | Ch:{channel:2d} | Note:{note:3d} | Vel:{velocity:3d}"
                color = Fore.GREEN if HAS_COLOR else ""
            else:
                msg = f"Note OFF | Ch:{channel:2d} | Note:{note:3d}"
                color = Fore.YELLOW if HAS_COLOR else ""
        
        elif msg_type == NOTE_OFF and len(midi_bytes) >= 3:
            note = midi_bytes[1]
            msg = f"Note OFF | Ch:{channel:2d} | Note:{note:3d}"
            color = Fore.YELLOW if HAS_COLOR else ""
        
        elif msg_type == CONTROL_CHANGE and len(midi_bytes) >= 3:
            cc = midi_bytes[1]
            value = midi_bytes[2]
            msg = f"CC       | Ch:{channel:2d} | CC:{cc:3d} | Val:{value:3d}"
            color = Fore.CYAN if HAS_COLOR else ""
        
        else:
            hex_str = ' '.join(f'{b:02X}' for b in midi_bytes)
            msg = f"MIDI     | {hex_str}"
            color = Fore.WHITE if HAS_COLOR else ""
        
        print(f"{color}[수신] {msg}{Style.RESET_ALL if HAS_COLOR else ''}")
    
    def start(self):
        """수신 시작"""
        # MIDI 포트 선택
        port_idx = self.select_midi_port()
        if port_idx < 0:
            print("MIDI 포트 선택이 취소되었습니다.")
            return
        
        ports = self.midi_out.get_ports()
        print(f"\n선택된 MIDI 포트: {ports[port_idx]}")
        
        # MIDI 출력 열기
        self.midi_out.open_port(port_idx)
        
        # RTP-MIDI 수신 시작
        self.rtp_midi.on_midi_received = self.on_midi_received
        self.rtp_midi.start_receiver(self.port, self.bind_address)
        
        self.running = True
        
        print(f"\n{'='*60}")
        print(f"  RTP-MIDI → MIDI 수신 시작")
        print(f"  수신 주소: {self.bind_address}:{self.port}")
        print(f"  MIDI 출력: {ports[port_idx]}")
        print(f"{'='*60}")
        print("\nRTP-MIDI 패킷 대기 중... (Ctrl+C로 종료)\n")
        
        # 메인 루프
        try:
            while self.running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\n\n종료 신호 수신...")
        finally:
            self.stop()
    
    def stop(self):
        """수신 중지"""
        self.running = False
        
        if self.midi_out:
            self.midi_out.close_port()
        
        if self.rtp_midi:
            stats = self.rtp_midi.get_stats()
            print(f"\n{'='*60}")
            print("  수신 통계")
            print(f"{'='*60}")
            print(f"  수신 패킷: {stats['packets_received']}")
            print(f"  수신 바이트: {stats['bytes_received']}")
            print(f"  세션 시간: {stats['uptime']:.1f}초")
            if stats['remote_address']:
                print(f"  송신자: {stats['remote_address'][0]}:{stats['remote_address'][1]}")
            print(f"{'='*60}\n")
            
            self.rtp_midi.stop()


def main():
    parser = argparse.ArgumentParser(
        description="RTP-MIDI 네트워크 패킷을 수신하여 MIDI 출력",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예제:
  %(prog)s
  %(prog)s --port 5004 --midi-port 0
  %(prog)s --bind 192.168.1.50 --port 5004
        """
    )
    
    parser.add_argument(
        '--port',
        type=int,
        default=5004,
        help='RTP-MIDI 수신 포트 (기본값: 5004)'
    )
    
    parser.add_argument(
        '--bind',
        default='0.0.0.0',
        help='바인딩 주소 (기본값: 0.0.0.0 - 모든 인터페이스)'
    )
    
    parser.add_argument(
        '--midi-port',
        type=int,
        default=None,
        help='MIDI 출력 포트 인덱스 (지정하지 않으면 선택 메뉴 표시)'
    )
    
    args = parser.parse_args()
    
    # 수신 프로그램 시작
    receiver = MIDIReceiver(
        port=args.port,
        bind_address=args.bind,
        midi_port=args.midi_port
    )
    
    receiver.start()


if __name__ == '__main__':
    main()
