# Subsystem Design Document — Speech Pipeline & Packaging

---

## 1. Feature Overview

The **Speech Pipeline & Packaging Subsystem** provides hands-free accessibility for NOVA and controls compilation pipelines for final distribution. The voice system monitors microphone streams on a background thread utilizing `openwakeword` to detect activation tags (e.g., "Hey Nova"), passing PCM frames to Whisper transcription blocks once triggered. The packaging subsystem sets up PyInstaller specs to compile the code layout and configuration assets into a standalone Windows 11 executable.

---

## 2. Functional Requirements

- **FR-1**: Capture microphone inputs continuously on a dedicated background thread using `pyaudio` or standard sound drivers.
- **FR-2**: Monitor incoming PCM audio frames to detect wake word triggers locally using `openwakeword`.
- **FR-3**: Expose interfaces to toggle listening modes (Continuous vs. Push-to-Talk) dynamically.
- **FR-4**: Pipe transcription outputs directly as intent inputs to the central Event Bus.
- **FR-5**: Package the Python script stack and defaults configuration templates into a standalone `.exe` using PyInstaller.
- **FR-6**: Exclude heavy local model parameters (Whisper, Piper weights) from the base `.exe` bundle, downloading them on-demand on first startup.

---

## 3. Non-Functional Requirements

- **NFR-1 (Zero CPU Lock)**: Audio capture and wake word checking must consume $<6\%$ CPU utilization during background idle.
- **NFR-2 (Latency)**: Time from wake word detection to audio stream ingestion startup must be under $80\text{ms}$.
- **NFR-3 (Packaging Isolation)**: The compiled application executable must boot independently of local developer Python environments.

---

## 4. User Flow

```
NOVA running in system tray (Background)
        │
        ▼ (Microphone captures sound)
[OpenWakeWord Thread Ingestion] ──► Detects "Hey Nova"? ──► [Yes] ──► Toggle GUI to "Listening"
                                                                         │
                                                                         ▼
                                                             [Audio capture stream]
                                                                         │
                                                                         ▼
                                                             [Whisper STT Transcribes]
                                                                         │
                                                                         ▼
                                                             [Event Bus Intent prompt]
```

---

## 5. Architecture

Decoupled into background voice pipelines (Infrastructure) and dynamic packaging rules (Root).

```
+-------------------------------------------------------------+
|                     Presentation Layer (GUI)                |
|  - Renders Active Listening Wave Animations                 |
+------------------------------▲------------------------------+
                               │ (WebSocket Event Bus)
+------------------------------┴------------------------------+
|                     Infrastructure Layer (Voice)            |
|  - PyAudio Mic Stream Ingestion                             |
|  - OpenWakeWord Listener Thread                             |
+------------------------------┬------------------------------+
                               │
+------------------------------▼------------------------------+
|                     Distribution Shell                      |
|  - PyInstaller compiler / Spec packaging configurations      |
+-------------------------------------------------------------+
```

---

## 6. Folder Structure

```
src/nova/infrastructure/voice/
├── __init__.py
├── wake_word.py       # OpenWakeWord background monitors
└── audio_stream.py    # Microphone PCM buffer handlers
nova.spec              # PyInstaller executable bundling rules
```

---

## 7. Classes

### `WakeWordListener`
Runs on a background thread. Manages the audio stream context, processes frame buffers, and triggers callbacks.

### `AudioStreamManager`
Safely opens and handles microphone channels, standardizing audio streams to $16,000\text{Hz}$ mono PCM.

---

## 8. Interfaces

```python
from abc import ABC, abstractmethod
from typing import Callable

class IWakeWordDetector(ABC):
    @abstractmethod
    def start_listening(self, callback: Callable[[str], None]) -> None:
        """Begin audio capture and register callback triggers."""
        pass

    @abstractmethod
    def stop_listening(self) -> None:
        """Close audio input streams."""
        pass
```

---

## 9. Dependencies

- **pyaudio** (>=0.2.14): Microphone access.
- **openwakeword** (>=0.5.1): Local wake word detector.
- **pyinstaller** (>=6.4.0): Application bundler.

---

## 10. Risks & Mitigations

### Risk A: Missing PyAudio C-bindings
- *Description*: PyAudio requires local portaudio binary drivers on Windows, which can fail to build during simple pip installs.
- *Mitigation*: Fall back to alternate libraries (like `sounddevice` or `pysoundfile`) or log the warning, deactivate hands-free voice trigger modes, and guide the user to manual input setups.

---

## 11. Security Considerations

- The microphone is a highly sensitive privacy point. Ensure that no audio data is stored on disk or sent over network sockets. The audio buffer is processed strictly in-memory and discarded.

---

## 12. Performance Considerations

- **Downsampling**: PyAudio inputs must be immediately downsampled to $16\text{ kHz}$ mono format to minimize memory buffers and CPU loads during wake word matches.

---

## 13. Logging Strategy

- Log audio device names discovered, microphone start approvals, wake word activations, and frame drop counts.

---

## 14. Error Handling Strategy

- Catch audio underflow errors, device disconnection warnings, and portaudio errors. Reconnect channels automatically.

---

## 15. Testing Strategy

- **Unit Tests**:
  - Mock PyAudio stream reads to feed pre-recorded PCM buffers (containing wake signals) to the detector.
  - Verify callback triggers are called.

---

## 16. Future Improvements

- Custom voice wake-word training, allowing users to define their own wake triggers locally (e.g. "Computer, run").

---

## 17. Estimated Complexity

- **Rating**: **Medium-High**
- **Justification**: Managing PyAudio dependencies on Windows and bundling compiled models into PyInstaller requires careful path configurations.

---

## 18. API Design

```python
class WakeWordListener(IWakeWordDetector):
    def __init__(self, sample_rate: int = 16000) -> None: ...
    def start_listening(self, callback: Callable[[], None]) -> None: ...
    def stop_listening(self) -> None: ...
```

---

## 19. Configuration Requirements

YAML settings inside `defaults.yaml`:
```yaml
voice:
  wake_word: "hey_nova"
  mic_index: null  # Auto-select default system microphone
  sensitivity: 0.5
```

---

## 20. Acceptance Criteria

- **AC-1**: Saying the wake word "Hey Nova" activates the listener callback.
- **AC-2**: Background idle thread uses $<6\%$ CPU cycles.
- **AC-3**: Unplugging the active microphone triggers fallback warnings without crashing.
- **AC-4**: PyInstaller compiles a single `nova.exe` executable that starts cleanly.
