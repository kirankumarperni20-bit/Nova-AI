import unittest
import io
import sys
from unittest.mock import patch
from nova.infrastructure.speech_stub import SpeechStub

class TestSpeechStub(unittest.TestCase):
    def test_speech_stub_instantiation(self):
        # Verify the speech engine initializes cleanly without raising exceptions
        speech = SpeechStub()
        self.assertIsNotNone(speech)
        speech.shutdown()

    def test_speech_stub_speak(self):
        # Verify speaking runs without throwing exceptions
        speech = SpeechStub()
        try:
            speech.speak("Hello testing")
        except Exception as e:
            self.fail(f"SpeechStub.speak raised an exception: {e}")
        finally:
            speech.shutdown()

    def test_speech_stub_fallback(self):
        # Verify fallback printing works when forced
        speech = SpeechStub()
        speech._fallback_active = True

        # Capture standard output using a StringIO redirect
        captured_output = io.StringIO()
        sys.stdout = captured_output
        try:
            speech.speak("Fallback Audio")
        finally:
            sys.stdout = sys.__stdout__  # Reset redirect
            speech.shutdown()

        self.assertIn("[NOVA Voice Output]: Fallback Audio", captured_output.getvalue())

if __name__ == "__main__":
    unittest.main()
