import time
import threading
import subprocess
import sys
import os

def run_gateway():
    print("Starting Gateway in background...")
    # Run gateway in a subprocess
    proc = subprocess.Popen(
        [sys.executable, "midi_gateway.py", "--virtual", "--name", "TestGateway"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    return proc

def check_ports():
    print("Checking ports...")
    import rtmidi
    midi_in = rtmidi.MidiIn()
    ports = midi_in.get_ports()
    print(f"Found ports: {ports}")
    return "TestGateway In" in ports or "TestGateway Out" in ports

def main():
    proc = run_gateway()
    try:
        # Wait a bit for gateway to start
        time.sleep(3)
        
        if check_ports():
            print("\nSUCCESS: Virtual ports are visible!")
        else:
            print("\nFAILURE: Virtual ports are NOT visible.")
            
    finally:
        print("Terminating Gateway...")
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    main()
