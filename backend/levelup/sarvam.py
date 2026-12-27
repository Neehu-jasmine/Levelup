"""The only file that talks to Sarvam. Everything else works with plain text and bytes."""

import json
import logging
import re
import time
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import httpx
from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError

from levelup.languages import Language
from levelup.packs import Voice

log = logging.getLogger(__name__)

HEAR_MODEL = "saaras:v4"
JUDGE_MODEL = "sarvam-prism"
TALK_MODEL = "sarvam-105b-conversations"
REPORT_MODEL = "gemma4"
"""An open model on Sarvam's Token Factory, for the longer weekly report."""
BANTER_MODEL = "gemma4"
"""Also from the Token Factory. For roasts and admitting defeat: its short
lines made more sense in a side by side test, above all in Telugu."""
TRANSLATE_MODEL = "sarvam-translate:v1"
DICTATE = "sarvam-dictate"
READ_PAGES = "sarvam-document-ai"
"""Names for the screen. Dictate and Document AI choose their own model."""
SENTENCE_END = re.compile(r"(?<=[.!?।])\s+")
RETRY_WAITS = (0.4, 1.2)
KEEP_OPEN = 50
"""Seconds."""
QUIET = 40
"""After this many seconds without a call, the connections may be closed."""
AT_ONCE = 3
"""Connections that one turn needs at the same moment."""
PAGE_SECONDS = 45
PAGE_DONE = {"completed", "partially_completed"}
PAGE_FAILED = {"failed", "rejected"}
BUSY = {429, 500, 502, 503, 504}


class SarvamError(Exception):
    """A Sarvam call failed. `out_of_credits` means retrying cannot help."""

    def __init__(self, step: str, out_of_credits: bool = False):
        super().__init__(f"Sarvam could not {step}")
        self.step = step
        self.out_of_credits = out_of_credits


@dataclass(frozen=True)
class Heard:
    """What Saaras understood, and which language it thinks that was."""

    text: str
    code: str | None = None
    probability: float = 0


def conversation(system: str, user: str, earlier: Sequence[tuple[str, str]]) -> list[dict]:
    said = [
        {"role": role, "content": text}
        for pair in earlier
        for role, text in zip(("user", "assistant"), pair, strict=True)
    ]
    return [{"role": "system", "content": system}, *said, {"role": "user", "content": user}]


class Sarvam:
    def __init__(self, api_key: str):
        self._last_call = -QUIET
        self._http = httpx.Client(
            timeout=20,
            follow_redirects=True,
            # Without this the connection closes after five quiet seconds, and the next turn waits
            # for a new one.
            limits=httpx.Limits(max_keepalive_connections=20, keepalive_expiry=KEEP_OPEN),
        )
        self._client = SarvamAI(api_subscription_key=api_key, httpx_client=self._http)

    def warm(self) -> None:
        """Opens the connections while somebody is still speaking. Costs no credits."""
        if time.monotonic() - self._last_call < QUIET:
            return
        self._last_call = time.monotonic()

        def knock(_: int) -> None:
            try:
                self._http.head("https://api.sarvam.ai/", timeout=5)
            except httpx.HTTPError:
                log.info("Sarvam could not be reached early")

        with ThreadPoolExecutor(AT_ONCE) as doors:
            list(doors.map(knock, range(AT_ONCE)))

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

    def catch(self, audio: bytes, mime: str, keyterms: list[str]) -> Heard:
        """Like `hear`, for somebody who may speak any language or a mix. English words inside
        another language stay in English letters."""
        extension = mime.split("/")[-1]
        result = self._call(
            "hear that",
            lambda: self._client.speech_to_text.transcribe(
                file=(f"clip.{extension}", audio, mime),
                model=HEAR_MODEL,
                mode="codemix",
                language_code="unknown",
                keyterms=keyterms,
                request_options={"max_retries": 0},
            ),
        )
        text = (result.transcript or "").strip()
        return Heard(text, result.language_code, result.language_probability or 0)

    def dictate(self, audio: bytes, mime: str, language: Language, rules: str) -> tuple[str, str]:
        """The finished text without false starts, and whatever `rules` ask for."""
        extension = mime.split("/")[-1]
        result = self._call(
            "hear that",
            lambda: self._client.dictate.transcribe(
                file=(f"clip.{extension}", audio, mime),
                # Dictate calls Odia or-IN. The other Sarvam services here call it od-IN.
                language_code="or-IN" if language.code == "od-IN" else language.code,
                mode=language.transcription,
                output_rules=rules,
                request_options={"max_retries": 0},
            ),
        )
        return result.text.strip(), (result.output and result.output.text) or ""

    def read_page(self, picture: bytes, mime: str, fields: dict) -> dict:
        """Pull `fields`, a JSON schema, out of a photographed page. Sarvam does this as a job."""
        job = self._call(
            "read that",
            lambda: self._client.doc_ai.extract(
                file=[(f"page.{mime.split('/')[-1]}", picture, mime)],
                schema=json.dumps(fields),
                output_format="json",
                request_options={"max_retries": 0},
            ),
        )
        started = time.monotonic()
        while (status := self._page_status(job.job_id)) not in PAGE_DONE:
            if status in PAGE_FAILED or time.monotonic() - started > PAGE_SECONDS:
                log.warning("Sarvam could not read a page: %s", status)
                raise SarvamError("read that")
            time.sleep(1)
        found = self._call("read that", lambda: self._client.doc_ai.get_results(job_id=job.job_id))
        return found.result or {}

    def _page_status(self, job_id: str) -> str:
        status = self._call("read that", lambda: self._client.doc_ai.get_status(job_id=job_id))
        return str(status.status)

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
        model: str = TALK_MODEL,
        temperature: float = 0.8,
    ) -> str:
        """`earlier` is what was just said, as (player, mentor) pairs."""
        result = self._call(
            "reply",
            lambda: self._client.chat.completions_v2(
                model=model,
                messages=conversation(system, user, earlier),
                temperature=temperature,
                max_tokens=longest,
                request_options={"max_retries": 0},
            ),
        )
        return (result.choices[0].message.content or "").strip()

    def pick_tools(
        self, system: str, user: str, tools: list[dict], earlier: Sequence[tuple[str, str]] = ()
    ) -> list[tuple[str, str]]:
        """The tools the model would use, as (name, arguments in JSON). It never runs them."""
        result = self._call(
            "reply",
            lambda: self._client.chat.completions_v2(
                model=TALK_MODEL,
                messages=conversation(system, user, earlier),
                tools=tools,
                tool_choice="auto",
                temperature=0,
                max_tokens=200,
                request_options={"max_retries": 0},
            ),
        )
        calls = result.choices[0].message.tool_calls or []
        return [(call.function.name, call.function.arguments) for call in calls]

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

    def translate(self, text: str, source: Language, target: Language) -> str:
        result = self._call(
            "translate that",
            lambda: self._client.text.translate(
                input=text,
                source_language_code=source.code,
                target_language_code=target.code,
                model=TRANSLATE_MODEL,
                request_options={"max_retries": 0},
            ),
        )
        return result.translated_text.strip()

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
                temperature=voice.temperature,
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

    def _call[T](self, step: str, request: Callable[[], T]) -> T:
        self._last_call = time.monotonic()
        return self._retry(step, request)

    @staticmethod
    def _retry[T](step: str, request: Callable[[], T]) -> T:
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
