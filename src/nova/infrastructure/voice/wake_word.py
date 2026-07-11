import threading
import time
import sys
from typing import Callable, Optional
from loguru import logger

class WakeWordListener:
    """
    Background Wake Word Ingestion Engine.
    Monitors microphone stream using PyAudio and classifies frames using OpenWakeWord.
    Degrades to a simulated callback stub if audio modules or hardware are missing.
    """

    def __init__(self, sensitivity: float = 0.5) -> None:
        self.sensitivity = sensitivity
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._fallback_mode = False
        self._callback: Optional[Callable[[], None]] = None

        # Verify dependencies
        try:
            import pyaudio
            import openwakeword
            self._pyaudio_module = pyaudio
            self._oww_module = openwakeword
            logger.info("Local PyAudio and OpenWakeWord modules found.")
        except ImportError as e:
            # Fall back to simulated execution mode
            logger.warning(
                f"Audio wake word modules not found ({e}). "
                "Wake word detection will operate in simulation/bypass mode."
            )
            self._fallback_mode = True

    def start_listening(self, callback: Callable[[], None]) -> None:
        """
        Start the background microphone monitoring thread.

        Args:
            callback: Function to invoke when wake word is detected.
        """
        if self._thread and self._thread.is_alive():
            logger.warning("WakeWordListener is already active.")
            return

        self._callback = callback
        self._stop_event.clear()

        # Start execution loop
        self._thread = threading.Thread(
            target=self._listening_loop,
            daemon=True,
            name="WakeWordMonitorThread"
        )
        self._thread.start()
        logger.info("Background Wake Word Monitor Thread started.")

    def stop_listening(self) -> None:
        """
        Signal background thread to terminate and close channels.
        """
        logger.info("Stopping Wake Word Monitor...")
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        logger.info("Wake Word Monitor stopped.")

    def trigger_simulated_wake(self) -> None:
        """
        Programmatically trigger a wake detection. Used for testing.
        """
        if self._callback:
            logger.info("Simulating manual wake word trigger...")
            self._callback()

    def _listening_loop(self) -> None:
        """
        Microphone frame capture and classification loop.
        """
        if self._fallback_mode:
            self._run_simulation_loop()
            return

        # Actual audio capture pipeline
        p = None
        stream = None
        try:
            p = self._pyaudio_module.PyAudio()
            # Enforce 16000Hz mono 16-bit PCM inputs (OpenWakeWord standard)
            stream = p.open(
                format=self._pyaudio_module.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=1280
            )

            from openwakeword.model import Model
            oww_model = Model(wakeword_models=["hey_nova"])

            logger.info("Microphone stream opened. Ingesting audio frames...")

            while not self._stop_event.is_set():
                try:
                    # Read PCM frames non-blocking
                    data = stream.read(1280, exception_on_overflow=False)
                    if len(data) == 0:
                        continue
                        
                    # Process prediction
                    prediction = oww_model.predict(data)
                    
                    # Check confidence threshold against sensitivity
                    for model_name, confidence in prediction.items():
                        if confidence >= self.sensitivity:
                            logger.info(f"Wake Word Detected: {model_name} (Confidence: {confidence:.2f})")
                            if self._callback:
                                self._callback()
                except Exception as e:
                    logger.error(f"Error reading audio frames: {e}")
                    time.sleep(0.1)

        except Exception as e:
            logger.error(f"Failed to open microphone stream ({e}). Switching to simulation mode.")
            self._fallback_mode = True
            self._run_simulation_loop()
        finally:
            if stream:
                try:
                    stream.stop_stream()
                    stream.close()
                except Exception:
                    pass
            if p:
                try:
                    p.terminate()
                except Exception:
                    pass

    def _run_simulation_loop(self) -> None:
        """
        Simulated listening block that sleeps and waits for stop events.
        """
        logger.info("Bypassed audio capture. Simulated listener thread idle.")
        while not self._stop_event.is_set():
            # In simulated mode, thread does not consume CPU, it simply sleeps
            time.sleep(0.5)
