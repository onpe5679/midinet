"""
RTP-MIDI 프로토콜 핵심 구현
RFC 4695 기반 송수신 로직
"""

import socket
import threading
import time
from typing import Callable, Optional, Tuple
from .packet import RTPPacket, MIDIPayload, create_rtp_midi_packet, parse_rtp_midi_packet
from .session import RTPMIDISession


class RTPMIDIProtocol:
    """RTP-MIDI 프로토콜 구현 클래스"""
    
    DEFAULT_PORT = 5004
    BUFFER_SIZE = 65536
    
    def __init__(self, session_name: str = "PythonRTPMIDI"):
        self.session = RTPMIDISession(session_name)
        self.socket: Optional[socket.socket] = None
        self.running = False
        self.receive_thread: Optional[threading.Thread] = None
        
        # 콜백 함수
        self.on_midi_received: Optional[Callable[[bytes], None]] = None
    
    def start_sender(self, host: str, port: int = DEFAULT_PORT):
        """송신 모드로 시작"""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.remote_address = (host, port)
        self.session.remote_address = self.remote_address
        self.session.start()
        print(f"[송신] RTP-MIDI 송신 시작: {host}:{port}")
    
    def start_receiver(self, port: int = DEFAULT_PORT, bind_address: str = "0.0.0.0"):
        """수신 모드로 시작"""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind((bind_address, port))
        
        self.running = True
        self.session.start()
        
        # 수신 스레드 시작
        self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
        self.receive_thread.start()
        
        print(f"[수신] RTP-MIDI 수신 대기 중: {bind_address}:{port}")
    
    def send_midi(self, midi_bytes: bytes):
        """MIDI 메시지 전송"""
        if not self.socket or not hasattr(self, 'remote_address'):
            raise RuntimeError("송신 모드가 시작되지 않았습니다")
        
        # RTP-MIDI 패킷 생성
        packet_data = create_rtp_midi_packet(
            midi_bytes=midi_bytes,
            sequence=self.session.get_next_sequence(),
            timestamp=self.session.get_timestamp(),
            ssrc=self.session.ssrc
        )
        
        # UDP로 전송
        self.socket.sendto(packet_data, self.remote_address)
        self.session.update_stats_sent(len(packet_data))
    
    def _receive_loop(self):
        """수신 루프 (별도 스레드에서 실행)"""
        while self.running:
            try:
                data, addr = self.socket.recvfrom(self.BUFFER_SIZE)
                self._handle_received_packet(data, addr)
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"[수신 오류] {e}")
    
    def _handle_received_packet(self, data: bytes, addr: Tuple[str, int]):
        """수신된 패킷 처리"""
        try:
            # RTP-MIDI 패킷 파싱
            rtp, midi_payload = parse_rtp_midi_packet(data)
            
            # 세션 정보 업데이트
            if not self.session.remote_ssrc:
                self.session.remote_ssrc = rtp.ssrc
                self.session.remote_address = addr
            
            self.session.update_stats_received(len(data))
            
            # MIDI 명령 처리
            for delta_time, midi_cmd in midi_payload.commands:
                if self.on_midi_received:
                    self.on_midi_received(midi_cmd)
                else:
                    # 기본 출력
                    midi_hex = ' '.join(f'{b:02X}' for b in midi_cmd)
                    print(f"[MIDI 수신] {midi_hex} (from {addr[0]}:{addr[1]})")
        
        except Exception as e:
            print(f"[패킷 처리 오류] {e}")
    
    def stop(self):
        """프로토콜 중지"""
        self.running = False
        
        if self.receive_thread:
            self.receive_thread.join(timeout=2.0)
        
        if self.socket:
            self.socket.close()
        
        self.session.stop()
        print("[중지] RTP-MIDI 프로토콜 중지됨")
    
    def get_stats(self):
        """통계 정보 반환"""
        return self.session.get_stats()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
