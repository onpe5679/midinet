"""
RTP-MIDI 프로토콜 테스트
패킷 생성/파싱, 송수신 기능 검증
"""

import time
import threading
from rtp_midi import RTPMIDIProtocol, RTPPacket, MIDIPayload
from rtp_midi.packet import create_rtp_midi_packet, parse_rtp_midi_packet


def test_rtp_packet_encoding():
    """RTP 패킷 인코딩/디코딩 테스트"""
    print("\n=== RTP 패킷 인코딩/디코딩 테스트 ===")
    
    # 패킷 생성
    original = RTPPacket()
    original.sequence_number = 12345
    original.timestamp = 67890
    original.ssrc = 0xDEADBEEF
    original.payload = b'\x90\x3C\x64'  # Note On, Middle C, Velocity 100
    
    # 인코딩
    encoded = original.encode()
    print(f"인코딩된 패킷 크기: {len(encoded)} bytes")
    print(f"원본: {original}")
    
    # 디코딩
    decoded = RTPPacket.decode(encoded)
    print(f"디코딩: {decoded}")
    
    # 검증
    assert decoded.sequence_number == original.sequence_number
    assert decoded.timestamp == original.timestamp
    assert decoded.ssrc == original.ssrc
    assert decoded.payload == original.payload
    
    print("✓ 패킷 인코딩/디코딩 성공\n")


def test_midi_payload_encoding():
    """MIDI 페이로드 인코딩/디코딩 테스트"""
    print("=== MIDI 페이로드 인코딩/디코딩 테스트 ===")
    
    # 페이로드 생성
    original = MIDIPayload()
    original.add_command(b'\x90\x3C\x64', delta_time=0)      # Note On
    original.add_command(b'\x80\x3C\x00', delta_time=100)    # Note Off
    original.add_command(b'\xB0\x07\x7F', delta_time=50)     # CC Volume Max
    
    print(f"원본 명령 수: {len(original.commands)}")
    
    # 인코딩
    encoded = original.encode()
    print(f"인코딩된 페이로드 크기: {len(encoded)} bytes")
    
    # 디코딩
    decoded = MIDIPayload.decode(encoded)
    print(f"디코딩된 명령 수: {len(decoded.commands)}")
    
    # 검증
    assert len(decoded.commands) == len(original.commands)
    
    for i, ((orig_dt, orig_cmd), (dec_dt, dec_cmd)) in enumerate(
        zip(original.commands, decoded.commands)
    ):
        print(f"  명령 {i+1}: DT={dec_dt}, MIDI={dec_cmd.hex().upper()}")
        assert orig_cmd == dec_cmd
    
    print("✓ MIDI 페이로드 인코딩/디코딩 성공\n")


def test_rtp_midi_packet():
    """RTP-MIDI 패킷 생성/파싱 테스트"""
    print("=== RTP-MIDI 패킷 생성/파싱 테스트 ===")
    
    # MIDI 메시지
    midi_msg = b'\x90\x48\x60'  # Note On, Note 72 (C5), Velocity 96
    
    # 패킷 생성
    packet_data = create_rtp_midi_packet(
        midi_bytes=midi_msg,
        sequence=999,
        timestamp=123456,
        ssrc=0xCAFEBABE
    )
    
    print(f"생성된 패킷 크기: {len(packet_data)} bytes")
    
    # 패킷 파싱
    rtp, midi_payload = parse_rtp_midi_packet(packet_data)
    
    print(f"RTP: seq={rtp.sequence_number}, ts={rtp.timestamp}, ssrc={rtp.ssrc:#x}")
    print(f"MIDI 명령 수: {len(midi_payload.commands)}")
    
    # 검증
    assert rtp.sequence_number == 999
    assert rtp.timestamp == 123456
    assert rtp.ssrc == 0xCAFEBABE
    assert len(midi_payload.commands) == 1
    assert midi_payload.commands[0][1] == midi_msg
    
    print("✓ RTP-MIDI 패킷 생성/파싱 성공\n")


def test_loopback_transmission():
    """로컬 루프백 송수신 테스트"""
    print("=== 로컬 루프백 송수신 테스트 ===")
    
    received_messages = []
    
    def on_receive(midi_bytes):
        received_messages.append(midi_bytes)
        print(f"  수신: {midi_bytes.hex().upper()}")
    
    # 수신기 시작
    receiver = RTPMIDIProtocol(session_name="TestReceiver")
    receiver.on_midi_received = on_receive
    receiver.start_receiver(port=15004, bind_address="127.0.0.1")
    
    # 송신기 시작
    sender = RTPMIDIProtocol(session_name="TestSender")
    sender.start_sender(host="127.0.0.1", port=15004)
    
    # 잠시 대기
    time.sleep(0.5)
    
    # 테스트 메시지 전송
    test_messages = [
        b'\x90\x3C\x64',  # Note On C4
        b'\x80\x3C\x00',  # Note Off C4
        b'\xB0\x07\x7F',  # CC Volume
    ]
    
    print("테스트 메시지 전송 중...")
    for msg in test_messages:
        sender.send_midi(msg)
        print(f"  송신: {msg.hex().upper()}")
        time.sleep(0.1)
    
    # 수신 대기
    time.sleep(0.5)
    
    # 통계 출력
    sender_stats = sender.get_stats()
    receiver_stats = receiver.get_stats()
    
    print(f"\n송신 통계: {sender_stats['packets_sent']} 패킷, {sender_stats['bytes_sent']} bytes")
    print(f"수신 통계: {receiver_stats['packets_received']} 패킷, {receiver_stats['bytes_received']} bytes")
    
    # 정리
    sender.stop()
    receiver.stop()
    
    # 검증
    assert len(received_messages) == len(test_messages)
    for sent, received in zip(test_messages, received_messages):
        assert sent == received
    
    print("✓ 로컬 루프백 송수신 성공\n")


def test_delta_time_encoding():
    """Delta time 가변 길이 인코딩 테스트"""
    print("=== Delta Time 가변 길이 인코딩 테스트 ===")
    
    test_cases = [
        0,          # 1 byte
        127,        # 1 byte
        128,        # 2 bytes
        16383,      # 2 bytes
        16384,      # 3 bytes
        2097151,    # 3 bytes
        2097152,    # 4 bytes
    ]
    
    for delta in test_cases:
        encoded = MIDIPayload._encode_delta_time(delta)
        decoded, length = MIDIPayload._decode_delta_time(encoded)
        
        print(f"  Delta={delta:7d} → {len(encoded)} bytes → Decoded={decoded:7d} ✓")
        assert delta == decoded
        assert len(encoded) == length
    
    print("✓ Delta time 인코딩 성공\n")


def run_all_tests():
    """모든 테스트 실행"""
    print("\n" + "="*60)
    print("  RTP-MIDI 프로토콜 테스트 시작")
    print("="*60)
    
    try:
        test_rtp_packet_encoding()
        test_midi_payload_encoding()
        test_rtp_midi_packet()
        test_delta_time_encoding()
        test_loopback_transmission()
        
        print("="*60)
        print("  ✓ 모든 테스트 통과!")
        print("="*60 + "\n")
        
        return True
    
    except AssertionError as e:
        print(f"\n✗ 테스트 실패: {e}\n")
        return False
    
    except Exception as e:
        print(f"\n✗ 오류 발생: {e}\n")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = run_all_tests()
    exit(0 if success else 1)
