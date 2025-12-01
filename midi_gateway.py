"""
MIDI Gateway - Hybrid Loopback + Network
가상 MIDI 포트 (loopMIDI 대체) + RTP-MIDI 네트워크 브릿지
Network-Only Relay: Virtual In → Network, Network → Virtual Out
"""

import argparse
import sys
import time
import threading
import hashlib
from datetime import datetime
from typing import Optional, Dict

try:
    from colorama import init, Fore, Style, Back
    init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False
    # Fallback for no colorama
    class _DummyColor:
        def __getattr__(self, name): return ''
    Fore = Style = Back = _DummyColor()

from rtp_midi import RTPMIDIProtocol
from virtual_midi import VirtualMIDIPort, check_virtual_midi_support

# Fixed virtual port names
VIRTUAL_IN_NAME = "MIDI Gateway In"
VIRTUAL_OUT_NAME = "MIDI Gateway Out"

class MIDIGateway:
    """
    Hybrid MIDI Gateway with built-in virtual ports

    Architecture (Network-Only Relay):
    - Virtual In → Network (only)
    - Network → Virtual Out (only)
    - Loop prevention: Network echo detection only
    """

    def __init__(self,
                 local_port: int = 5004,
                 remote_host: Optional[str] = None,
                 remote_port: int = 5004,
                 echo_ttl: float = 0.5):

        self.local_port = local_port
        self.remote_host = remote_host
        self.remote_port = remote_port
        self.echo_ttl = echo_ttl

        # Virtual ports (always used)
        self.virtual_in: Optional[VirtualMIDIPort] = None
        self.virtual_out: Optional[VirtualMIDIPort] = None

        # RTP-MIDI protocol
        self.rtp_sender: Optional[RTPMIDIProtocol] = None
        self.rtp_receiver = RTPMIDIProtocol(session_name="Gateway-RX")

        # State
        self.running = False
        self.start_time = None

        # Network echo cache (single cache for simplicity)
        self.network_echo_cache: Dict[str, float] = {}
        self.cache_lock = threading.Lock()

        # Statistics
        self.stats_lock = threading.Lock()
        self.stats = {
            'local_to_network': 0,      # Virtual In → Network
            'network_to_local': 0,      # Network → Virtual Out
            'dropped_network_echo': 0,  # Echo loops prevented
            'total_messages': 0
        }

    def _get_message_hash(self, midi_bytes: bytes) -> str:
        """Generate message hash for echo detection"""
        return hashlib.md5(midi_bytes).hexdigest()

    def _is_network_echo(self, midi_bytes: bytes) -> bool:
        """
        Check if message is a network echo.
        Returns True if this message was recently sent to OR received from network.
        """
        msg_hash = self._get_message_hash(midi_bytes)
        now = time.time()

        with self.cache_lock:
            if msg_hash in self.network_echo_cache:
                timestamp = self.network_echo_cache[msg_hash]
                if now - timestamp < self.echo_ttl:
                    return True  # Within TTL = echo detected
            return False

    def _mark_network_message(self, midi_bytes: bytes):
        """Mark a message as sent/received via network"""
        msg_hash = self._get_message_hash(midi_bytes)
        now = time.time()

        with self.cache_lock:
            self.network_echo_cache[msg_hash] = now

    def _cleanup_cache(self):
        """Periodic cache cleanup (removes expired entries)"""
        now = time.time()
        with self.cache_lock:
            expired = [k for k, v in self.network_echo_cache.items()
                      if now - v > self.echo_ttl]
            for k in expired:
                del self.network_echo_cache[k]

    def on_virtual_input(self, midi_bytes: bytes):
        """
        Virtual Port Input → Network
        Strategy: Send to network ONLY (no local echo)
        """
        if not midi_bytes:
            return

        # Check network echo (did this come back from network?)
        if self._is_network_echo(midi_bytes):
            with self.stats_lock:
                self.stats['dropped_network_echo'] += 1
            return

        try:
            # Send to network
            if self.rtp_sender:
                self.rtp_sender.send_midi(midi_bytes)
                self._mark_network_message(midi_bytes)

                with self.stats_lock:
                    self.stats['local_to_network'] += 1
                    self.stats['total_messages'] += 1

            self._print_message("IN→NET", midi_bytes, Fore.GREEN)

        except Exception as e:
            print(f"{Fore.RED}[오류] Virtual input 처리: {e}{Style.RESET_ALL}")

    def on_network_received(self, midi_bytes: bytes):
        """
        Network → Virtual Port Output
        Strategy: Output to Virtual Out ONLY
        """
        if not midi_bytes:
            return

        # Check network echo (did we just send this?)
        if self._is_network_echo(midi_bytes):
            with self.stats_lock:
                self.stats['dropped_network_echo'] += 1
            return

        try:
            # Send to virtual output
            if self.virtual_out:
                self.virtual_out.send_message(midi_bytes)
                self._mark_network_message(midi_bytes)

                with self.stats_lock:
                    self.stats['network_to_local'] += 1
                    self.stats['total_messages'] += 1

            self._print_message("NET→OUT", midi_bytes, Fore.CYAN)

        except Exception as e:
            print(f"{Fore.RED}[오류] Network 수신 처리: {e}{Style.RESET_ALL}")

    def _print_message(self, direction: str, midi_bytes: bytes, color):
        """Print MIDI message with formatted output"""
        if not midi_bytes:
            return

        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        status = midi_bytes[0]
        msg_type = status & 0xF0
        channel = (status & 0x0F) + 1

        # Format message based on type
        if msg_type == 0x90 and len(midi_bytes) >= 3:  # Note ON
            note, vel = midi_bytes[1], midi_bytes[2]
            if vel > 0:
                msg = f"Note ON  Ch:{channel:2d} Note:{note:3d} Vel:{vel:3d}"
            else:
                msg = f"Note OFF Ch:{channel:2d} Note:{note:3d}"
        elif msg_type == 0x80 and len(midi_bytes) >= 3:  # Note OFF
            msg = f"Note OFF Ch:{channel:2d} Note:{midi_bytes[1]:3d}"
        elif msg_type == 0xB0 and len(midi_bytes) >= 3:  # CC
            msg = f"CC       Ch:{channel:2d} CC:{midi_bytes[1]:3d}  Val:{midi_bytes[2]:3d}"
        else:
            msg = f"MIDI     {' '.join(f'{b:02X}' for b in midi_bytes)}"

        print(f"{color}[{timestamp}] {direction:10s} | {msg}{Style.RESET_ALL}")

    def _print_banner(self):
        """Print startup banner"""
        print(f"\n{Fore.CYAN}{'='*60}")
        print(f"  MIDI Gateway - Network MIDI Bridge")
        print(f"{'='*60}{Style.RESET_ALL}")
        print(f"\n  Virtual Ports:")
        print(f"    Input : {VIRTUAL_IN_NAME}")
        print(f"    Output: {VIRTUAL_OUT_NAME}")
        print(f"\n  Network:")
        print(f"    Listen: 0.0.0.0:{self.local_port}")
        if self.remote_host:
            print(f"    Remote: {self.remote_host}:{self.remote_port}")
        else:
            print(f"    Mode  : Receive only")
        print(f"\n  Loop Prevention:")
        print(f"    Echo TTL: {self.echo_ttl}s")
        print(f"\n{Fore.YELLOW}  Ready! Press Ctrl+C to stop.{Style.RESET_ALL}\n")

    def start(self):
        """Start gateway"""
        print(f"\n{Fore.CYAN}=== MIDI Gateway 시작 ==={Style.RESET_ALL}")

        # Check virtual MIDI driver
        if not check_virtual_midi_support():
            print(f"{Fore.RED}오류: teVirtualMIDI 드라이버를 사용할 수 없습니다.{Style.RESET_ALL}")
            print("\n설치 방법:")
            print("  1. 다운로드: https://www.tobias-erichsen.de/software/virtualmidi.html")
            print("  2. teVirtualMIDIDriver.exe 설치")
            print("  3. 컴퓨터 재시작")
            print("  4. Gateway 다시 실행")
            return

        try:
            # Create virtual input port
            self.virtual_in = VirtualMIDIPort(VIRTUAL_IN_NAME, is_input=True)
            self.virtual_in.set_callback(self.on_virtual_input)
            self.virtual_in.open()
            print(f"{Fore.GREEN}[OK] 가상 입력 포트: {VIRTUAL_IN_NAME}{Style.RESET_ALL}")

            # Create virtual output port
            self.virtual_out = VirtualMIDIPort(VIRTUAL_OUT_NAME, is_input=False)
            self.virtual_out.open()
            print(f"{Fore.GREEN}[OK] 가상 출력 포트: {VIRTUAL_OUT_NAME}{Style.RESET_ALL}")

        except Exception as e:
            print(f"{Fore.RED}가상 포트 생성 실패: {e}{Style.RESET_ALL}")
            print("\n가능한 원인:")
            print("  - 다른 Gateway 인스턴스가 이미 실행 중")
            print("  - 다른 프로그램이 같은 이름의 포트 사용 중")
            return

        # Start network
        self.rtp_receiver.on_midi_received = self.on_network_received
        self.rtp_receiver.start_receiver(self.local_port, "0.0.0.0")
        print(f"{Fore.GREEN}[OK] 네트워크 수신: 0.0.0.0:{self.local_port}{Style.RESET_ALL}")

        if self.remote_host:
            self.rtp_sender = RTPMIDIProtocol(session_name="Gateway-TX")
            self.rtp_sender.start_sender(self.remote_host, self.remote_port)
            print(f"{Fore.GREEN}[OK] 네트워크 송신: {self.remote_host}:{self.remote_port}{Style.RESET_ALL}")

        self.running = True
        self.start_time = time.time()

        # Print banner
        self._print_banner()

        # Start monitoring thread
        threading.Thread(target=self._monitor_loop, daemon=True).start()

        # Start cache cleanup thread
        threading.Thread(target=self._cache_cleanup_loop, daemon=True).start()

        try:
            while self.running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}종료 신호 감지...{Style.RESET_ALL}")
        finally:
            self.stop()

    def _monitor_loop(self):
        """Monitoring loop (print stats every 5 seconds)"""
        while self.running:
            time.sleep(5)
            self._print_stats()

    def _cache_cleanup_loop(self):
        """Cache cleanup loop (every 1 second)"""
        while self.running:
            time.sleep(1)
            self._cleanup_cache()

    def _print_stats(self):
        """Print statistics"""
        with self.stats_lock:
            uptime = time.time() - self.start_time
            print(f"\n{Back.BLUE}{Fore.WHITE}[ Gateway Stats - {uptime:.0f}s ]{Style.RESET_ALL}")
            print(f"  Virtual In → Network  : {self.stats['local_to_network']:5d}")
            print(f"  Network → Virtual Out : {self.stats['network_to_local']:5d}")
            print(f"  Echo Loops Prevented  : {self.stats['dropped_network_echo']:5d}")
            print(f"  Total Messages        : {self.stats['total_messages']:5d}")

            if self.remote_host:
                print(f"  Network Peer          : {self.remote_host}:{self.remote_port}")

            # Cache size
            with self.cache_lock:
                cache_size = len(self.network_echo_cache)
            print(f"  Echo Cache Size       : {cache_size:5d}")

            print(f"{Fore.BLUE}{'─'*50}{Style.RESET_ALL}\n")

    def stop(self):
        """Stop gateway gracefully"""
        print(f"\n{Fore.YELLOW}Shutting down...{Style.RESET_ALL}")

        self.running = False

        # Stop network
        if self.rtp_receiver:
            self.rtp_receiver.stop()
        if self.rtp_sender:
            self.rtp_sender.stop()

        # Close virtual ports
        if self.virtual_in:
            self.virtual_in.close()
            print("  ✓ Closed Virtual In port")
        if self.virtual_out:
            self.virtual_out.close()
            print("  ✓ Closed Virtual Out port")

        # Print final stats
        print(f"\n{Fore.CYAN}=== Final Statistics ==={Style.RESET_ALL}")
        self._print_stats()

        print(f"{Fore.GREEN}Gateway stopped cleanly.{Style.RESET_ALL}\n")


def main():
    parser = argparse.ArgumentParser(
        description="MIDI Gateway - Network MIDI Bridge with Virtual Ports",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Receive only mode (listen for network messages)
  python midi_gateway.py

  # Bidirectional mode (send and receive)
  python midi_gateway.py --remote 192.168.1.100

  # Custom ports
  python midi_gateway.py --remote 192.168.1.100 --port 5005 --remote-port 5004

  # Adjust echo detection window
  python midi_gateway.py --remote 192.168.1.100 --echo-ttl 0.3

Connection Guide:
  StreamDeck MIDI Plugin:
    - Output → "MIDI Gateway In"
    - Input ← "MIDI Gateway Out"

  Studio One (or any DAW):
    - Input ← "MIDI Gateway Out"
    - Output → "MIDI Gateway In"
        """
    )

    parser.add_argument('--port', type=int, default=5004,
                       help='Local UDP port (default: 5004)')
    parser.add_argument('--remote',
                       help='Remote host IP for bidirectional mode')
    parser.add_argument('--remote-port', type=int, default=5004,
                       help='Remote UDP port (default: 5004)')
    parser.add_argument('--echo-ttl', type=float, default=0.5,
                       help='Echo detection window in seconds (default: 0.5)')

    args = parser.parse_args()

    gateway = MIDIGateway(
        local_port=args.port,
        remote_host=args.remote,
        remote_port=args.remote_port,
        echo_ttl=args.echo_ttl
    )
    gateway.start()


if __name__ == '__main__':
    main()
