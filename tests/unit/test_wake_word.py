import unittest
import time
from unittest.mock import MagicMock
from nova.infrastructure.voice.wake_word import WakeWordListener

class TestWakeWordListener(unittest.TestCase):
    def test_listener_initialization(self):
        listener = WakeWordListener()
        self.assertIsNotNone(listener)

    def test_simulated_wake_callback(self):
        listener = WakeWordListener()
        
        # Register a mock callback function
        callback = MagicMock()
        listener.start_listening(callback)
        
        # Trigger simulation
        listener.trigger_simulated_wake()
        
        # Verify callback was executed
        callback.assert_called_once()
        listener.stop_listening()

    def test_thread_lifecycle(self):
        listener = WakeWordListener()
        callback = MagicMock()
        
        # Verify thread is not active before start
        self.assertFalse(listener._thread and listener._thread.is_alive())
        
        listener.start_listening(callback)
        
        # Verify thread started successfully
        self.assertTrue(listener._thread and listener._thread.is_alive())
        
        listener.stop_listening()
        
        # Verify thread joins and stops
        self.assertFalse(listener._thread and listener._thread.is_alive())

if __name__ == "__main__":
    unittest.main()
