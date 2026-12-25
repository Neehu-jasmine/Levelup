"""One turn of conversation: words in, a safe line in the mentor's voice out."""

import logging
import random
import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from levelup import safety
from levelup.languages import LANGUAGES
from levelup.packs import Pack, Voice
from levelup.prompts import coach_prompt, pick_angle, support_prompt, victory_prompt
from levelup.safety import Mode, Reading
from levelup.sarvam import Sarvam, SarvamError
from levelup.student import Student

log = logging.getLogger(__name__)

WRITING_ATTEMPTS = 2


@dataclass(frozen=True)
class Reply:
    mode: Mode
    excuse: bool
    spoken: str
    voice: Voice
    stored: bool
    """True when this is a prewritten line rather than one the model wrote."""
    intent: str = "talk"
    excuse_kind: str | None = None
    checked: bool = True
    used: tuple[str, ...] = ()
    """The comedy topic and title, remembered so they are not used again soon."""


class Companion:
    def __init__(self, sarvam: Sarvam):
        self._sarvam = sarvam

    def hear(self, audio: bytes, mime: str, language: str, pack: Pack) -> str:
        return self._sarvam.hear(audio, mime, LANGUAGES[language], pack.keyterms)

    def reply(self, text: str, student: Student, pack: Pack) -> Reply:
        reading = self.read(text)
        if student.resting and reading.excuse:
            reading = Reading(Mode.SUPPORT)
        voice = pack.voices[student.language]
        if reading.mode is not Mode.COACH:
            voice = voice.softened()

        used: tuple[str, ...] = ()
        if reading.mode in safety.FIXED_MODES:
            spoken, stored = safety.stored_reply(reading.mode, student.language), True
        else:
            angle = pick_angle(student.memory.used)
            if reading.mode is Mode.SUPPORT:
                prompt, earlier = support_prompt(pack, student.language, student.nickname), ()
            else:
                prompt = coach_prompt(pack, student, reading, angle)
                earlier = student.memory.conversation
                used = angle.used if reading.excuse else ()
            line = self._write(prompt, text, earlier, safety.questions_for_reply(reading))
            spoken, stored = line or stored_line(student, pack, reading), line is None

        return Reply(
            mode=reading.mode,
            excuse=reading.excuse,
            spoken=spoken,
            voice=voice,
            stored=stored,
            intent=reading.intent,
            excuse_kind=reading.excuse_kind,
            checked=reading.checked,
            used=used,
        )

    def celebrate(self, student: Student, pack: Pack, title: str, minutes: int) -> Reply:
        """The mentor reacting to a mission that was really finished."""
        won = Reading(Mode.COACH, win=True)
        line = self._write(
            victory_prompt(pack, student, title, minutes),
            "Mission finished.",
            (),
            safety.questions_for_reply(won),
        )
        return Reply(
            mode=Mode.COACH,
            excuse=False,
            spoken=line or safety.stored_reply("win", student.language),
            voice=pack.voices[student.language],
            stored=line is None,
            intent=won.intent,
        )

    def speak(self, reply: Reply, language: str) -> Iterator[bytes]:
        return self._sarvam.speak(reply.spoken, LANGUAGES[language], reply.voice)

    def read(self, text: str) -> Reading:
        words = safety.read_words(text)
        try:
            scores = self._sarvam.judge(text, safety.MESSAGE_QUESTIONS)
        except SarvamError:
            scores = None
        return safety.combine(words, scores)

    def caption(self, spoken: str, language: str) -> str:
        """What the screen shows: Hinglish is spoken from mixed script, read in English letters."""
        if not LANGUAGES[language].romanise_caption:
            return spoken
        try:
            return self._sarvam.romanise(spoken)
        except SarvamError:
            return spoken

    def _write(
        self, prompt: str, text: str, earlier: Sequence[tuple[str, str]], questions: dict[str, dict]
    ) -> str | None:
        """A line that passed the check, or None if none did."""
        try:
            for _ in range(WRITING_ATTEMPTS):
                line = clean(self._sarvam.talk(prompt, text, earlier))
                if line and safety.reply_is_safe(self._sarvam.judge(line, questions)):
                    return line
        except SarvamError:
            log.warning("Using a stored line because Sarvam failed")
        return None


def stored_line(student: Student, pack: Pack, reading: Reading) -> str:
    """A prewritten line. An excuse still gets a real roast, unless they chose gentle teasing."""
    if reading.excuse and student.roast_level > 1:
        return random.choice(pack.mentor.examples[student.language])
    if reading.intent in ("win", "accept"):
        return safety.stored_reply(reading.intent, student.language)
    return safety.stored_reply(reading.mode, student.language)


def clean(line: str) -> str:
    """Remove stage directions and markup that would otherwise be read aloud."""
    line = re.sub(r"\*[^*]*\*|\([^)]*\)|\[[^\]]*\]", " ", line)
    line = re.sub(r'["“”«»#_`]', "", line)
    return re.sub(r"\s+", " ", line).strip()
