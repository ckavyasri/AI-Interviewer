from typing import Protocol


class TranscriptionError(RuntimeError):
    pass


class TranscriptionService(Protocol):
    def transcribe(self, audio_bytes: bytes) -> str: ...


class UnavailableTranscriptionService:
    def transcribe(self, audio_bytes: bytes) -> str:
        raise TranscriptionError(
            "No speech-to-text provider is configured. No transcript was created."
        )
