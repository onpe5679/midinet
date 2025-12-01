import unittest
import time
from midi_gateway import MIDIGateway

class TestLoopPrevention(unittest.TestCase):
    def setUp(self):
        # Initialize gateway without actual ports or network
        self.gateway = MIDIGateway(local_port=5000, use_virtual=False)
        
    def test_loop_detection(self):
        """Test if the same message is detected as a loop within TTL"""
        msg = b'\x90\x3C\x7F' # Note On
        
        # First time: Should not be a loop
        is_loop = self.gateway._is_loop(msg)
        self.assertFalse(is_loop, "First message should not be a loop")
        
        # Immediate second time: Should be a loop
        is_loop = self.gateway._is_loop(msg)
        self.assertTrue(is_loop, "Immediate duplicate should be detected as loop")
        
        # Different message: Should not be a loop
        msg2 = b'\x90\x3D\x7F'
        is_loop = self.gateway._is_loop(msg2)
        self.assertFalse(is_loop, "Different message should not be a loop")
        
    def test_loop_ttl(self):
        """Test if loop cache expires after TTL"""
        msg = b'\x90\x3C\x7F'
        self.gateway.CACHE_TTL = 0.1 # Short TTL for testing
        
        self.gateway._is_loop(msg) # Cache it
        
        time.sleep(0.2) # Wait for expiration
        
        is_loop = self.gateway._is_loop(msg)
        self.assertFalse(is_loop, "Expired message should not be a loop")

if __name__ == '__main__':
    unittest.main()
