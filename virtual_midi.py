"""
Virtual MIDI Port Implementation for Windows
Uses pytemidi (wrapper for teVirtualMIDI) to create virtual ports.
"""

import sys
import time
import threading
from typing import Optional, Callable, List

try:
    # pytemidi raises Error on import if DLL is missing
    import pytemidi
    HAS_VIRTUAL_MIDI = True
except ImportError:
    HAS_VIRTUAL_MIDI = False
except Exception as e:
    HAS_VIRTUAL_MIDI = False
    print(f"Warning: Virtual MIDI support not available: {e}")

class VirtualMIDIPort:
    """Virtual MIDI Port Wrapper using pytemidi"""
    
    def __init__(self, port_name: str, is_input: bool = True):
        self.port_name = port_name
        self.is_input = is_input
        self.device = None
        self.running = False
        self.callback: Optional[Callable[[bytes], None]] = None
        
        if not HAS_VIRTUAL_MIDI:
            raise RuntimeError("teVirtualMIDI driver not installed or pytemidi load failed.")

    def open(self):
        """Create and open the virtual port"""
        try:
            self.device = pytemidi.Device(self.port_name)
            
            if self.is_input:
                # Register callback before creation
                self.device.register_callback(self._pytemidi_callback)
            
            self.device.create()
            self.running = True
            print(f"Virtual Port Created: {self.port_name}")
            
        except Exception as e:
            raise RuntimeError(f"Failed to create virtual port '{self.port_name}': {e}")

    def close(self):
        """Close the virtual port"""
        self.running = False
        if self.device:
            self.device.close()
            self.device = None

    def set_callback(self, callback: Callable[[bytes], None]):
        """Set callback for received data"""
        self.callback = callback

    def _pytemidi_callback(self, device, midi_bytes):
        """Internal callback from pytemidi"""
        if self.callback and midi_bytes:
            self.callback(bytes(midi_bytes))

    def send_message(self, message: bytes):
        """Send MIDI message"""
        if not self.device:
            return
            
        try:
            self.device.send(message)
        except Exception as e:
            print(f"Error sending to virtual port: {e}")

def check_virtual_midi_support() -> bool:
    """Check if Virtual MIDI is supported"""
    return HAS_VIRTUAL_MIDI
