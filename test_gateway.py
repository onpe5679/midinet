"""
MIDI 게이트웨이 간단 테스트 (MIDI 포트 불필요)
두 개의 게이트웨이를 로컬에서 실행하여 테스트
"""

import sys
import time
import threading
from rtp_midi import RTPMIDIProtocol

def test_bidirectional_gateway():
    """양방향 게이트웨이 테스트"""
    
    print("\n" + "="*80)
    print("  양방향 게이트웨이 테스트")
    print("="*80 + "\n")
    
    # 통계
    stats = {
        'gw1_to_gw2': 0,
        'gw2_to_gw1': 0,
    }
    
    # 게이트웨이 1 콜백
    def gw1_received(midi_bytes):
        stats['gw2_to_gw1'] += 1
        hex_str = ' '.join(f'{b:02X}' for b in midi_bytes)
        print(f"[GW1 수신] ← GW2: {hex_str}")
    
    # 게이트웨이 2 콜백
    def gw2_received(midi_bytes):
        stats['gw1_to_gw2'] += 1
        hex_str = ' '.join(f'{b:02X}' for b in midi_bytes)
        print(f"[GW2 수신] ← GW1: {hex_str}")
    
    # 게이트웨이 1: 포트 5004 수신, 5005로 송신
    gw1_rx = RTPMIDIProtocol(session_name="Gateway1-RX")
    gw1_rx.on_midi_received = gw1_received
    gw1_rx.start_receiver(port=5004, bind_address="127.0.0.1")
    
    gw1_tx = RTPMIDIProtocol(session_name="Gateway1-TX")
    gw1_tx.start_sender(host="127.0.0.1", port=5005)
    
    print("✓ 게이트웨이 1: 수신(5004) → 송신(5005)")
    
    # 게이트웨이 2: 포트 5005 수신, 5004로 송신
    gw2_rx = RTPMIDIProtocol(session_name="Gateway2-RX")
    gw2_rx.on_midi_received = gw2_received
    gw2_rx.start_receiver(port=5005, bind_address="127.0.0.1")
    
    gw2_tx = RTPMIDIProtocol(session_name="Gateway2-TX")
    gw2_tx.start_sender(host="127.0.0.1", port=5004)
    
    print("✓ 게이트웨이 2: 수신(5005) → 송신(5004)")
    
    time.sleep(0.5)
    
    print("\n" + "-"*80)
    print("  양방향 통신 테스트 시작")
    print("-"*80 + "\n")
    
    # 테스트 메시지
    test_messages = [
        (b'\x90\x3C\x64', "Note ON C4"),
        (b'\x80\x3C\x00', "Note OFF C4"),
        (b'\xB0\x07\x7F', "CC Volume Max"),
    ]
    
    # GW1 → GW2 테스트
    print("[GW1 → GW2 방향 테스트]")
    for midi_msg, desc in test_messages:
        hex_str = ' '.join(f'{b:02X}' for b in midi_msg)
        print(f"[GW1 송신] → GW2: {hex_str} ({desc})")
        gw1_tx.send_midi(midi_msg)
        time.sleep(0.2)
    
    time.sleep(0.5)
    
    # GW2 → GW1 테스트
    print("\n[GW2 → GW1 방향 테스트]")
    for midi_msg, desc in test_messages:
        hex_str = ' '.join(f'{b:02X}' for b in midi_msg)
        print(f"[GW2 송신] → GW1: {hex_str} ({desc})")
        gw2_tx.send_midi(midi_msg)
        time.sleep(0.2)
    
    time.sleep(0.5)
    
    # 통계 출력
    print("\n" + "="*80)
    print("  최종 통계")
    print("="*80)
    print(f"GW1 → GW2: {stats['gw1_to_gw2']} 메시지")
    print(f"GW2 → GW1: {stats['gw2_to_gw1']} 메시지")
    
    # 검증
    if stats['gw1_to_gw2'] == 3 and stats['gw2_to_gw1'] == 3:
        print("\n✓ 양방향 통신 테스트 성공!")
        result = True
    else:
        print("\n✗ 양방향 통신 테스트 실패")
        result = False
    
    print("="*80 + "\n")
    
    # 정리
    gw1_rx.stop()
    gw1_tx.stop()
    gw2_rx.stop()
    gw2_tx.stop()
    
    return result


def test_monitoring():
    """모니터링 기능 테스트"""
    
    print("\n" + "="*80)
    print("  실시간 모니터링 테스트")
    print("="*80 + "\n")
    
    message_count = [0]
    
    def on_receive(midi_bytes):
        message_count[0] += 1
        hex_str = ' '.join(f'{b:02X}' for b in midi_bytes)
        timestamp = time.strftime("%H:%M:%S")
        print(f"[{timestamp}] 수신: {hex_str} (총 {message_count[0]}개)")
    
    # 수신기
    receiver = RTPMIDIProtocol(session_name="Monitor-RX")
    receiver.on_midi_received = on_receive
    receiver.start_receiver(port=15004, bind_address="127.0.0.1")
    
    # 송신기
    sender = RTPMIDIProtocol(session_name="Monitor-TX")
    sender.start_sender(host="127.0.0.1", port=15004)
    
    time.sleep(0.3)
    
    print("5초 동안 메시지 전송 중...\n")
    
    start_time = time.time()
    while time.time() - start_time < 5:
        # Note On/Off 반복
        sender.send_midi(b'\x90\x3C\x64')  # Note On
        time.sleep(0.3)
        sender.send_midi(b'\x80\x3C\x00')  # Note Off
        time.sleep(0.3)
    
    time.sleep(0.5)
    
    # 통계
    stats = receiver.get_stats()
    print(f"\n{'='*80}")
    print(f"  수신 통계")
    print(f"{'='*80}")
    print(f"총 메시지: {message_count[0]}")
    print(f"패킷: {stats['packets_received']}")
    print(f"바이트: {stats['bytes_received']}")
    print(f"{'='*80}\n")
    
    sender.stop()
    receiver.stop()
    
    return message_count[0] > 0


if __name__ == '__main__':
    print("\n🎵 MIDI 게이트웨이 테스트 시작\n")
    
    try:
        # 양방향 테스트
        test1 = test_bidirectional_gateway()
        
        # 모니터링 테스트
        test2 = test_monitoring()
        
        # 결과
        if test1 and test2:
            print("\n✓ 모든 테스트 통과!\n")
            sys.exit(0)
        else:
            print("\n✗ 일부 테스트 실패\n")
            sys.exit(1)
    
    except Exception as e:
        print(f"\n✗ 오류 발생: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)
