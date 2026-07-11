from abc import ABC, abstractmethod

class ISpeechEngine(ABC):
    """
    Contract for the Speech Synthesis Subsystem.
    Declared in the Domain layer, implemented in the Infrastructure layer.
    """

    @abstractmethod
    def speak(self, text: str) -> None:
        """
        Synthesize text and play audio output.
        
        Args:
            text: The text string to vocalize.
        """
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """
        Release audio drivers and cleanup active handles.
        """
        pass
