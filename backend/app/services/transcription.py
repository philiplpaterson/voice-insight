"""Transcription service using AssemblyAI with speaker diarization."""

import logging
from dataclasses import dataclass
from pathlib import Path

import assemblyai as aai

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class TranscriptSegment:
    """A single segment of transcribed audio."""

    speaker: str
    text: str
    start_time: int  # milliseconds
    end_time: int  # milliseconds
    confidence: float | None = None


@dataclass
class TranscriptionResult:
    """Result from transcription service."""

    segments: list[TranscriptSegment]
    full_text: str
    duration_seconds: float
    language: str | None = None
    speaker_count: int | None = None


class TranscriptionService:
    """Service for transcribing audio files using AssemblyAI with speaker diarization."""

    def __init__(self) -> None:
        self._configured = False

    def _ensure_configured(self) -> None:
        """Configure AssemblyAI client on first use."""
        if not self._configured:
            aai.settings.api_key = settings.ASSEMBLYAI_API_KEY
            self._configured = True

    async def transcribe(self, file_path: str | Path) -> TranscriptionResult:
        """
        Transcribe an audio file using AssemblyAI with speaker diarization.
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"Audio file not found: {file_path}")

        self._ensure_configured()

        logger.info(f"Starting transcription with diarization for: {file_path.name}")

        # Configure transcription with speaker diarization
        config = aai.TranscriptionConfig(
            speaker_labels=True,  # Enable speaker diarization
            speakers_expected=None,  # Auto-detect number of speakers
        )

        # AssemblyAI's SDK is synchronous, so we run it in a thread
        transcriber = aai.Transcriber()
        transcript = transcriber.transcribe(str(file_path), config=config)

        if transcript.status == aai.TranscriptStatus.error:
            raise RuntimeError(f"Transcription failed: {transcript.error}")

        # Parse utterances with speaker labels
        segments = self._parse_utterances(transcript)
        duration = (transcript.audio_duration or 0) / 1000.0  # Convert ms to seconds

        # Count unique speakers
        unique_speakers = set(seg.speaker for seg in segments)

        logger.info(
            f"Transcription complete: {len(segments)} segments, "
            f"{len(unique_speakers)} speakers, {duration:.1f}s duration"
        )

        return TranscriptionResult(
            segments=segments,
            full_text=transcript.text or "",
            duration_seconds=duration,
            language=None,  # AssemblyAI auto-detects but doesn't expose language
            speaker_count=len(unique_speakers),
        )

    def _parse_utterances(self, transcript: aai.Transcript) -> list[TranscriptSegment]:
        """Parse AssemblyAI transcript utterances into TranscriptSegment objects."""
        segments = []

        # Use utterances which are grouped by speaker
        utterances = transcript.utterances or []

        for utterance in utterances:
            segment = TranscriptSegment(
                speaker=f"Speaker {utterance.speaker}",
                text=utterance.text.strip(),
                start_time=utterance.start,  # Already in milliseconds
                end_time=utterance.end,
                confidence=utterance.confidence,
            )
            segments.append(segment)

        return segments


transcription_service = TranscriptionService()
