"""
간단한 RTP-MIDI 송수신 예제
가상 MIDI 포트 없이 직접 테스트
"""

import time
from rtp_midi import RTPMIDIProtocol


def example_sender():
    """송신 예제"""
    print("\n=== RTP-MIDI 송신 예제 ===\n")
    
    # 송신기 생성
    sender = RTPMIDIProtocol(session_name="ExampleSender")
    sender.start_sender(host="127.0.0.1", port=5004)
    
    print("MIDI 메시지 전송 중...\n")
    
    try:
        # C 메이저 스케일 연주
        notes = [60, 62, 64, 65, 67, 69, 71, 72]  # C, D, E, F, G, A, B, C
        
        for note in notes:
            # Note On
            note_on = bytes([0x90, note, 100])  # Channel 1, Velocity 100
            sender.send_midi(note_on)
            print(f"♪ Note ON:  {note} (Velocity: 100)")
            
            time.sleep(0.3)
            
            # Note Off
            note_off = bytes([0x80, note, 0])
            sender.send_midi(note_off)
            print(f"  Note OFF: {note}")
            
            time.sleep(0.1)
        
        print("\n전송 완료!")
        
        # 통계 출력
        stats = sender.get_stats()
        print(f"\n전송 패킷: {stats['packets_sent']}")
        print(f"전송 바이트: {stats['bytes_sent']}")
    
    finally:
        sender.stop()


def example_receiver():
    """수신 예제"""
    print("\n=== RTP-MIDI 수신 예제 ===\n")
    
    # 수신 콜백
    def on_midi(midi_bytes):
        status = midi_bytes[0]
        if status == 0x90 and len(midi_bytes) >= 3:
            note = midi_bytes[1]
            velocity = midi_bytes[2]
            print(f"♪ Note ON:  {note} (Velocity: {velocity})")
        elif status == 0x80 and len(midi_bytes) >= 3:
            note = midi_bytes[1]
            print(f"  Note OFF: {note}")
        else:
            hex_str = ' '.join(f'{b:02X}' for b in midi_bytes)
            print(f"MIDI: {hex_str}")
    
    # 수신기 생성
    receiver = RTPMIDIProtocol(session_name="ExampleReceiver")
    receiver.on_midi_received = on_midi
    receiver.start_receiver(port=5004)
    
    print("RTP-MIDI 수신 대기 중... (10초 후 자동 종료)\n")
    
    try:
        time.sleep(10)
    except KeyboardInterrupt:
        print("\n종료...")
    finally:
        # 통계 출력
        stats = receiver.get_stats()
        print(f"\n수신 패킷: {stats['packets_received']}")
        print(f"수신 바이트: {stats['bytes_received']}")
        
        receiver.stop()


def example_loopback():
    """로컬 루프백 예제 (송신+수신)"""
    print("\n=== RTP-MIDI 로컬 루프백 예제 ===\n")
    
    # 수신 콜백
    def on_midi(midi_bytes):
        status = midi_bytes[0]
        if status == 0x90 and len(midi_bytes) >= 3:
            note = midi_bytes[1]
            velocity = midi_bytes[2]
            print(f"  [수신] Note ON:  {note} (Velocity: {velocity})")
        elif status == 0x80 and len(midi_bytes) >= 3:
            note = midi_bytes[1]
            print(f"  [수신] Note OFF: {note}")
    
    # 수신기 시작
    receiver = RTPMIDIProtocol(session_name="LoopbackReceiver")
    receiver.on_midi_received = on_midi
    receiver.start_receiver(port=5004, bind_address="127.0.0.1")
    
    # 송신기 시작
    sender = RTPMIDIProtocol(session_name="LoopbackSender")
    sender.start_sender(host="127.0.0.1", port=5004)
    
    time.sleep(0.5)
    
    try:
        print("C 메이저 코드 전송 중...\n")
        
        # C 메이저 코드 (C, E, G)
        chord_notes = [60, 64, 67]
        
        # 코드 On
        for note in chord_notes:
            note_on = bytes([0x90, note, 80])
            sender.send_midi(note_on)
            print(f"[송신] Note ON:  {note}")
            time.sleep(0.05)
        
        time.sleep(1.0)
        
        # 코드 Off
        for note in chord_notes:
            note_off = bytes([0x80, note, 0])
            sender.send_midi(note_off)
            print(f"[송신] Note OFF: {note}")
            time.sleep(0.05)
        
        time.sleep(0.5)
        
        print("\n전송 완료!")
    
    finally:
        # 통계 출력
        sender_stats = sender.get_stats()
        receiver_stats = receiver.get_stats()
        
        print(f"\n[송신] 패킷: {sender_stats['packets_sent']}, "
              f"바이트: {sender_stats['bytes_sent']}")
        print(f"[수신] 패킷: {receiver_stats['packets_received']}, "
              f"바이트: {receiver_stats['bytes_received']}")
        
        sender.stop()
        receiver.stop()


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
        
        if mode == 'send':
            example_sender()
        elif mode == 'receive':
            example_receiver()
        elif mode == 'loopback':
            example_loopback()
        else:
            print("사용법:")
            print("  python example_simple.py send      # 송신 예제")
            print("  python example_simple.py receive   # 수신 예제")
            print("  python example_simple.py loopback  # 루프백 예제")
    else:
        # 기본: 루프백 예제 실행
        example_loopback()
