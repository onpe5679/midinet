"""
RTP-MIDI 세션 관리
연결 설정, 타임스탬프 동기화, 세션 유지
"""

import time
import random
from typing import Optional, Dict


class RTPMIDISession:
    """RTP-MIDI 세션 관리 클래스"""
    
    def __init__(self, session_name: str = "PythonRTPMIDI"):
        self.session_name = session_name
        self.ssrc = self._generate_ssrc()
        self.sequence_number = random.randint(0, 65535)
        self.timestamp_offset = random.randint(0, 0xFFFFFFFF)
        self.start_time = time.time()
        
        # 세션 상태
        self.is_active = False
        self.remote_ssrc: Optional[int] = None
        self.remote_address: Optional[tuple] = None
        
        # 통계
        self.packets_sent = 0
        self.packets_received = 0
        self.bytes_sent = 0
        self.bytes_received = 0
    
    @staticmethod
    def _generate_ssrc() -> int:
        """고유한 SSRC 생성"""
        return random.randint(1, 0xFFFFFFFF)
    
    def get_next_sequence(self) -> int:
        """다음 시퀀스 번호 반환"""
        seq = self.sequence_number
        self.sequence_number = (self.sequence_number + 1) & 0xFFFF
        return seq
    
    def get_timestamp(self) -> int:
        """현재 RTP 타임스탬프 반환 (90kHz clock)"""
        elapsed = time.time() - self.start_time
        # MIDI uses 90kHz clock (same as video)
        timestamp = int(elapsed * 90000) + self.timestamp_offset
        return timestamp & 0xFFFFFFFF
    
    def start(self):
        """세션 시작"""
        self.is_active = True
        self.start_time = time.time()
    
    def stop(self):
        """세션 종료"""
        self.is_active = False
    
    def update_stats_sent(self, packet_size: int):
        """송신 통계 업데이트"""
        self.packets_sent += 1
        self.bytes_sent += packet_size
    
    def update_stats_received(self, packet_size: int):
        """수신 통계 업데이트"""
        self.packets_received += 1
        self.bytes_received += packet_size
    
    def get_stats(self) -> Dict:
        """세션 통계 반환"""
        uptime = time.time() - self.start_time if self.is_active else 0
        
        return {
            'session_name': self.session_name,
            'ssrc': f"{self.ssrc:#x}",
            'is_active': self.is_active,
            'uptime': uptime,
            'packets_sent': self.packets_sent,
            'packets_received': self.packets_received,
            'bytes_sent': self.bytes_sent,
            'bytes_received': self.bytes_received,
            'remote_ssrc': f"{self.remote_ssrc:#x}" if self.remote_ssrc else None,
            'remote_address': self.remote_address,
        }
    
    def __repr__(self):
        return (f"RTPMIDISession(name='{self.session_name}', "
                f"ssrc={self.ssrc:#x}, active={self.is_active})")
