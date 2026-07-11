import sys
import threading
from nova.domain.interfaces import ISpeechEngine

class SpeechStub(ISpeechEngine):
    """
    Concrete Speech Synthesis Engine implementation.
    Tries to utilize pyttsx3 (SAPI5 on Windows), falling back to print-only if unavailable.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._engine = None
        self._fallback_active = False

        try:
            import pyttsx3
            # Initialize the TTS engine in a thread-safe lock
            self._engine = pyttsx3.init()
            # Set default speed and volume
            self._engine.setProperty("rate", 175)
            self._engine.setProperty("volume", 0.9)
        except Exception as e:
            # Fall back to print-only loop silently, logging the warning to stderr
            print(
                f"[Speech Engine Warning] Local voice synthesis initialization failed ({e}). "
                "Operating in text-only mode.",
                file=sys.stderr
            )
            self._fallback_active = True

    def speak(self, text: str) -> None:
        """
        Speak text using SAPI5 voice or print it if fallback is active.
        """
        if not text:
            return

        with self._lock:
            if self._fallback_active or not self._engine:
                # Print output to stdout with a visual voice marker
                print(f"[NOVA Voice Output]: {text}")
                return

            try:
                # Speak via pyttsx3 synchronous blocks
                self._engine.say(text)
                self._engine.runAndWait()
            except Exception as e:
                # Catch runtime audio error, log to stderr, and print text response
                print(f"[Speech Engine Runtime Error] {e}", file=sys.stderr)
                print(f"[NOVA Voice Output (Fallback)]: {text}")

    def shutdown(self) -> None:
        """
        Release engine references.
        """
        with self._lock:
            if self._engine:
                try:
                    del self._engine
                    self._engine = None
                except Exception:
                    pass
