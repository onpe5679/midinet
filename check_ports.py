import rtmidi

def list_ports():
    midi_in = rtmidi.MidiIn()
    midi_out = rtmidi.MidiOut()
    
    print("\n=== 현재 시스템의 MIDI 포트 목록 ===")
    
    print("\n[입력 포트 (Input)]")
    in_ports = midi_in.get_ports()
    if in_ports:
        for i, p in enumerate(in_ports):
            print(f"  {i}: {p}")
    else:
        print("  (없음)")
        
    print("\n[출력 포트 (Output)]")
    out_ports = midi_out.get_ports()
    if out_ports:
        for i, p in enumerate(out_ports):
            print(f"  {i}: {p}")
    else:
        print("  (없음)")
    print("\n==================================\n")

if __name__ == "__main__":
    list_ports()
