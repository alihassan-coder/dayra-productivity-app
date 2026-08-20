from __future__ import annotations

import httpx

from app.agents.provider import AIProviderError

ALLOWED_AUDIO_TYPES = {
    "audio/aac",
    "audio/m4a",
    "audio/mp4",
    "audio/mpeg",
    "audio/ogg",
    "audio/wav",
    "audio/webm",
    "video/mp4",
}
MAX_AUDIO_BYTES = 20 * 1024 * 1024


class VoiceTranscriber:
    """Server-side STT. Keys remain on the backend; TTS is performed by Expo Speech."""

    def __init__(
        self, provider: str, api_key: str, model: str, client: httpx.AsyncClient | None = None
    ):
        if provider not in {"openai", "groq"}:
            raise ValueError("Voice transcription provider must be openai or groq")
        self.provider = provider
        self.api_key = api_key
        self.model = model
        self.client = client or httpx.AsyncClient(timeout=60)

    async def transcribe(self, data: bytes, filename: str, content_type: str) -> str:
        if not data:
            raise ValueError("The recording is empty")
        if len(data) > MAX_AUDIO_BYTES:
            raise ValueError("The recording is too large")
        normalized_type = content_type.split(";", 1)[0].lower()
        if normalized_type not in ALLOWED_AUDIO_TYPES:
            raise ValueError("Unsupported audio format")
        base = (
            "https://api.openai.com/v1"
            if self.provider == "openai"
            else "https://api.groq.com/openai/v1"
        )
        try:
            response = await self.client.post(
                f"{base}/audio/transcriptions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                data={"model": self.model, "response_format": "json"},
                files={"file": (filename, data, normalized_type)},
            )
            response.raise_for_status()
            text = response.json().get("text", "").strip()
        except (httpx.HTTPError, ValueError) as exc:
            raise AIProviderError(
                "I couldn't understand that recording. Please try again."
            ) from exc
        if not text:
            raise AIProviderError("I couldn't hear any speech in that recording.")
        return text
