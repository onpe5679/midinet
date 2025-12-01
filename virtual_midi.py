"""
Virtual MIDI Port Implementation for Windows
Uses pytemidi (wrapper for teVirtualMIDI) to create virtual ports.
"""

import sys
import time
import threading
from typing import Optional, Callable, List


# Custom exceptions
class VirtualMIDIError(Exception):
    """Base exception for virtual MIDI errors"""
    pass


class DriverNotFoundError(VirtualMIDIError):
    """teVirtualMIDI driver not found or not installed"""
    pass


class PortExistsError(VirtualMIDIError):
    """Port with the same name already exists"""
    pass


# Check for pytemidi availability
try:
    import pytemidi
    HAS_VIRTUAL_MIDI = True
except ImportError:
    HAS_VIRTUAL_MIDI = False
except Exception as e:
    HAS_VIRTUAL_MIDI = False
    _driver_error = str(e)


class VirtualMIDIPort:
    """
    Virtual MIDI Port Wrapper using pytemidi

    Supports context manager:
        with VirtualMIDIPort("My Port", is_input=True) as port:
            port.set_callback(my_callback)
            # ... use port ...
        # Automatically closed
    """

    def __init__(self, port_name: str, is_input: bool = True):
        self.port_name = port_name
        self.is_input = is_input
        self.device = None
        self.running = False
        self.callback: Optional[Callable[[bytes], None]] = None

        if not HAS_VIRTUAL_MIDI:
            raise DriverNotFoundError(
                "teVirtualMIDI driver not installed or pytemidi not available.\n"
                "Download: https://www.tobias-erichsen.de/software/virtualmidi.html"
            )

    def open(self):
        """Create and open the virtual port"""
        if not HAS_VIRTUAL_MIDI:
            raise DriverNotFoundError("teVirtualMIDI driver not available")

        try:
            self.device = pytemidi.Device(self.port_name)

            if self.is_input:
                # Register callback before creation
                self.device.register_callback(self._pytemidi_callback)

            self.device.create()
            self.running = True

        except Exception as e:
            error_msg = str(e).lower()

            # Detect specific error types
            if "already exist" in error_msg or "duplicate" in error_msg:
                raise PortExistsError(
                    f"Port '{self.port_name}' already exists. "
                    "Another instance may be running."
                )
            elif "driver" in error_msg or "dll" in error_msg:
                raise DriverNotFoundError(
                    f"teVirtualMIDI driver error: {e}\n"
                    "Please reinstall the driver."
                )
            else:
                raise VirtualMIDIError(
                    f"Failed to create virtual port '{self.port_name}': {e}"
                )

    def close(self):
        """Close the virtual port"""
        self.running = False
        if self.device:
            try:
                self.device.close()
            except Exception:
                pass  # Ignore errors during cleanup
            finally:
                self.device = None

    def set_callback(self, callback: Callable[[bytes], None]):
        """Set callback for received MIDI data"""
        self.callback = callback

    def _pytemidi_callback(self, device, midi_bytes):
        """Internal callback from pytemidi"""
        if self.callback and midi_bytes:
            try:
                self.callback(bytes(midi_bytes))
            except Exception as e:
                print(f"Error in MIDI callback: {e}")

    def send_message(self, message: bytes):
        """Send MIDI message through the virtual port"""
        if not self.device or not self.running:
            return

        try:
            self.device.send(message)
        except Exception as e:
            print(f"Error sending to virtual port '{self.port_name}': {e}")

    # Context manager support
    def __enter__(self):
        """Context manager entry"""
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
        return False  # Don't suppress exceptions


def check_virtual_midi_support() -> bool:
    """
    Check if Virtual MIDI (teVirtualMIDI) is supported.

    Returns:
        True if driver is installed and available
        False otherwise
    """
    return HAS_VIRTUAL_MIDI
