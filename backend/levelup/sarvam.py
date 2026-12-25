"""The only file that talks to Sarvam. Everything else works with plain text and bytes."""

import logging
import re
import time
from collections.abc import Callable, Iterator, Sequence

import httpx
from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError

from levelup.languages import Language
from levelup.packs import Voice

log = logging.getLogger(__name__)

HEAR_MODEL = "saaras:v4"
JUDGE_MODEL = "sarvam-prism"
TALK_MODEL = "sarvam-105b-conversations"
SENTENCE_END = re.compile(r"(?<=[.!?।])\s+")
RETRY_WAITS = (0.4, 1.2)
BUSY = {429, 500, 502, 503, 504}


class SarvamError(Exception):
    """A Sarvam call failed. `out_of_credits` means retrying cannot help."""

    def __init__(self, step: str, out_of_credits: bool = False):
        super().__init__(f"Sarvam could not {step}")
        self.step = step
        self.out_of_credits = out_of_credits


class Sarvam:
    def __init__(self, api_key: str):
        self._client = SarvamAI(api_subscription_key=api_key, timeout=20)

    def hear(self, audio: bytes, mime: str, language: Language, keyterms: list[str]) -> str:
        extension = mime.split("/")[-1]
        result = self._call(
            "hear that",
            lambda: self._client.speech_to_text.transcribe(
                file=(f"clip.{extension}", audio, mime),
                model=HEAR_MODEL,
                mode=language.transcription,
                language_code=language.code,
                keyterms=keyterms,
                request_options={"max_retries": 0},
            ),
        )
        return (result.transcript or "").strip()

    def judge(self, text: str, questions: dict[str, dict]) -> dict[str, float]:
        """Ask yes/no questions about a text. Returns the probability of yes for each."""
        result = self._call(
            "check that",
            lambda: self._client.decisions.create(
                model=JUDGE_MODEL,
                state=text,
                questions={
                    key: {"type": "noul", **question} for key, question in questions.items()
                },
                request_options={"max_retries": 0},
            ),
        )
        return {key: result.answers[key].noul for key in questions}

    def talk(
        self,
        system: str,
        user: str,
        earlier: Sequence[tuple[str, str]] = (),
        longest: int = 300,
    ) -> str:
        """`earlier` is what was just said, as (player, mentor) pairs."""
        said = [
            {"role": role, "content": text}
            for pair in earlier
            for role, text in zip(("user", "assistant"), pair, strict=True)
        ]
        result = self._call(
            "reply",
            lambda: self._client.chat.completions_v2(
                model=TALK_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    *said,
                    {"role": "user", "content": user},
                ],
                temperature=0.8,
                max_tokens=longest,
                request_options={"max_retries": 0},
            ),
        )
        return (result.choices[0].message.content or "").strip()

    def romanise(self, text: str) -> str:
        result = self._call(
            "write the caption",
            lambda: self._client.text.transliterate(
                input=text,
                source_language_code="hi-IN",
                target_language_code="en-IN",
                request_options={"max_retries": 0},
            ),
        )
        return result.transliterated_text

    def speak(self, text: str, language: Language, voice: Voice) -> Iterator[bytes]:
        """Stream MP3. The first chunk is fetched here, so a failure raises before any playback."""

        if voice.model == "bulbul:v3":
            # Bulbul v3 sometimes stops before the last sentence. On its own line, each is spoken.
            text = SENTENCE_END.sub("\n", text)

        def start() -> tuple[bytes, Iterator[bytes]]:
            stream = self._client.text_to_speech.convert_stream(
                text=text,
                language_code=language.code,
                model=voice.model,
                speaker=voice.speaker,
                pitch=voice.pitch,
                pace=voice.pace,
                loudness=voice.loudness,
                output_audio_codec="mp3",
                request_options={"max_retries": 0},
            )
            return next(stream, b""), stream

        first, rest = self._call("speak", start)
        if not first:
            raise SarvamError("speak")

        def chunks() -> Iterator[bytes]:
            yield first
            yield from rest

        return chunks()

    @staticmethod
    def _call[T](step: str, request: Callable[[], T]) -> T:
        for wait in (*RETRY_WAITS, None):
            try:
                return request()
            except ApiError as error:
                log.warning("Sarvam could not %s: HTTP %s", step, error.status_code)
                if wait is None or error.status_code not in BUSY:
                    raise SarvamError(step, out_of_credits=error.status_code == 402) from error
            except httpx.HTTPError as error:
                log.warning("Sarvam could not %s: %s", step, type(error).__name__)
                if wait is None:
                    raise SarvamError(step) from error
            time.sleep(wait)
        raise AssertionError("unreachable")
