"""
RTP 패킷 구조 파싱 및 생성
RFC 3550 (RTP) 및 RFC 4695 (RTP-MIDI) 기반
"""

import struct
import time
from typing import List, Tuple, Optional


class RTPPacket:
    """RTP 패킷 클래스"""
    
    # RTP 헤더 상수
    RTP_VERSION = 2
    MIDI_PAYLOAD_TYPE = 97  # Dynamic payload type for MIDI
    
    def __init__(self):
        self.version = self.RTP_VERSION
        self.padding = 0
        self.extension = 0
        self.csrc_count = 0
        self.marker = 0
        self.payload_type = self.MIDI_PAYLOAD_TYPE
        self.sequence_number = 0
        self.timestamp = 0
        self.ssrc = 0
        self.payload = b''
    
    def encode(self) -> bytes:
        """RTP 패킷을 바이트로 인코딩"""
        # RTP 헤더 (12 bytes)
        # Byte 0: V(2), P(1), X(1), CC(4)
        byte0 = (self.version << 6) | (self.padding << 5) | \
                (self.extension << 4) | self.csrc_count
        
        # Byte 1: M(1), PT(7)
        byte1 = (self.marker << 7) | self.payload_type
        
        header = struct.pack(
            '!BBHII',
            byte0,
            byte1,
            self.sequence_number,
            self.timestamp,
            self.ssrc
        )
        
        return header + self.payload
    
    @classmethod
    def decode(cls, data: bytes) -> 'RTPPacket':
        """바이트 데이터를 RTP 패킷으로 디코딩"""
        if len(data) < 12:
            raise ValueError("RTP 패킷이 너무 짧습니다 (최소 12바이트 필요)")
        
        packet = cls()
        
        # 헤더 파싱
        byte0, byte1, seq, ts, ssrc = struct.unpack('!BBHII', data[:12])
        
        packet.version = (byte0 >> 6) & 0x03
        packet.padding = (byte0 >> 5) & 0x01
        packet.extension = (byte0 >> 4) & 0x01
        packet.csrc_count = byte0 & 0x0F
        
        packet.marker = (byte1 >> 7) & 0x01
        packet.payload_type = byte1 & 0x7F
        
        packet.sequence_number = seq
        packet.timestamp = ts
        packet.ssrc = ssrc
        
        # 페이로드 추출
        header_size = 12 + (packet.csrc_count * 4)
        packet.payload = data[header_size:]
        
        return packet
    
    def __repr__(self):
        return (f"RTPPacket(seq={self.sequence_number}, "
                f"ts={self.timestamp}, ssrc={self.ssrc:#x}, "
                f"payload_len={len(self.payload)})")


class MIDIPayload:
    """RTP-MIDI 페이로드 클래스"""
    
    def __init__(self):
        self.commands = []  # List of (delta_time, midi_command) tuples
    
    def add_command(self, midi_bytes: bytes, delta_time: int = 0):
        """MIDI 명령 추가"""
        self.commands.append((delta_time, midi_bytes))
    
    def encode(self) -> bytes:
        """MIDI 페이로드를 바이트로 인코딩"""
        if not self.commands:
            return b''
        
        payload = b''
        
        # RTP-MIDI 페이로드 헤더
        # B = flags, Z = 0, P = 0, LEN = command section length
        flags = 0x80  # B flag set (short header)
        
        # 명령 섹션 구성
        command_section = b''
        for delta_time, midi_cmd in self.commands:
            # Delta time encoding (variable length)
            delta_bytes = self._encode_delta_time(delta_time)
            command_section += delta_bytes + midi_cmd
        
        # 길이 필드 (command section length)
        cmd_len = len(command_section)
        if cmd_len > 0x0FFF:
            raise ValueError("Command section too long")
        
        # 페이로드 헤더 (short format)
        header = struct.pack('!H', (flags << 8) | (cmd_len & 0x0FFF))
        
        payload = header + command_section
        
        return payload
    
    @classmethod
    def decode(cls, data: bytes) -> 'MIDIPayload':
        """바이트 데이터를 MIDI 페이로드로 디코딩"""
        if len(data) < 2:
            return cls()
        
        payload = cls()
        
        # 헤더 파싱
        header = struct.unpack('!H', data[:2])[0]
        flags = (header >> 8) & 0xFF
        cmd_len = header & 0x0FFF
        
        # 명령 섹션 파싱
        offset = 2
        while offset < len(data) and offset < (2 + cmd_len):
            # Delta time 디코딩
            delta_time, delta_len = cls._decode_delta_time(data[offset:])
            offset += delta_len
            
            # MIDI 명령 추출
            if offset >= len(data):
                break
            
            status_byte = data[offset]
            midi_len = cls._get_midi_message_length(status_byte)
            
            if offset + midi_len <= len(data):
                midi_cmd = data[offset:offset + midi_len]
                payload.add_command(midi_cmd, delta_time)
                offset += midi_len
            else:
                break
        
        return payload
    
    @staticmethod
    def _encode_delta_time(delta: int) -> bytes:
        """Delta time을 가변 길이로 인코딩"""
        if delta < 0x80:
            return bytes([delta])
        elif delta < 0x4000:
            return bytes([0x80 | (delta >> 7), delta & 0x7F])
        elif delta < 0x200000:
            return bytes([
                0x80 | (delta >> 14),
                0x80 | ((delta >> 7) & 0x7F),
                delta & 0x7F
            ])
        else:
            return bytes([
                0x80 | (delta >> 21),
                0x80 | ((delta >> 14) & 0x7F),
                0x80 | ((delta >> 7) & 0x7F),
                delta & 0x7F
            ])
    
    @staticmethod
    def _decode_delta_time(data: bytes) -> Tuple[int, int]:
        """가변 길이 delta time 디코딩 (값, 바이트 수)"""
        if not data:
            return 0, 0
        
        delta = 0
        length = 0
        
        for i, byte in enumerate(data[:4]):
            delta = (delta << 7) | (byte & 0x7F)
            length += 1
            if not (byte & 0x80):
                break
        
        return delta, length
    
    @staticmethod
    def _get_midi_message_length(status_byte: int) -> int:
        """MIDI 메시지 길이 반환"""
        # Channel Voice Messages
        if 0x80 <= status_byte <= 0xEF:
            msg_type = status_byte & 0xF0
            if msg_type in [0x80, 0x90, 0xA0, 0xB0, 0xE0]:
                return 3  # Note Off/On, Aftertouch, CC, Pitch Bend
            elif msg_type in [0xC0, 0xD0]:
                return 2  # Program Change, Channel Pressure
        
        # System Messages
        elif status_byte == 0xF0:  # SysEx start
            return 1  # Variable length, need to find 0xF7
        elif status_byte in [0xF1, 0xF3]:
            return 2  # MTC Quarter Frame, Song Select
        elif status_byte == 0xF2:
            return 3  # Song Position Pointer
        elif status_byte in [0xF6, 0xF8, 0xFA, 0xFB, 0xFC, 0xFE, 0xFF]:
            return 1  # Tune Request, Clock, Start, Continue, Stop, Active Sensing, Reset
        
        return 1  # Default
    
    def __repr__(self):
        return f"MIDIPayload(commands={len(self.commands)})"


def create_rtp_midi_packet(midi_bytes: bytes, sequence: int, 
                           timestamp: int, ssrc: int) -> bytes:
    """RTP-MIDI 패킷 생성 헬퍼 함수"""
    # RTP 패킷 생성
    rtp = RTPPacket()
    rtp.sequence_number = sequence
    rtp.timestamp = timestamp
    rtp.ssrc = ssrc
    
    # MIDI 페이로드 생성
    midi_payload = MIDIPayload()
    midi_payload.add_command(midi_bytes, delta_time=0)
    rtp.payload = midi_payload.encode()
    
    return rtp.encode()


def parse_rtp_midi_packet(data: bytes) -> Tuple[RTPPacket, MIDIPayload]:
    """RTP-MIDI 패킷 파싱 헬퍼 함수"""
    rtp = RTPPacket.decode(data)
    midi_payload = MIDIPayload.decode(rtp.payload)
    return rtp, midi_payload
