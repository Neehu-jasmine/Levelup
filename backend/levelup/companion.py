"""One turn of conversation: words in, a safe line in the mentor's voice out."""

import logging
import random
import re
import time
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from datetime import date
from functools import lru_cache
from typing import TYPE_CHECKING

from psycopg import Connection

from levelup import cards, coach, dreams, live, neutral, promises, safety
from levelup.languages import LANGUAGES, well_formed
from levelup.memory import DREAM, Dream
from levelup.missions import SHORT_MINUTES, TWISTS
from levelup.packs import Pack, Voice, load_packs
from levelup.prompts import (
    FRIEND_ROASTS,
    MOST_ROAST_WORDS,
    card_prompt,
    card_won_prompt,
    coach_prompt,
    gym_facts,
    gym_prompt,
    level_of,
    live_prompt,
    pick_angle,
    report_prompt,
    support_prompt,
    told_prompt,
    victory_prompt,
    what_to_throw,
)
from levelup.safety import Mode, Reading, Tone
from levelup.sarvam import (
    BANTER_MODEL,
    JUDGE_MODEL,
    REPORT_MODEL,
    TALK_MODEL,
    TRANSLATE_MODEL,
    Heard,
    Sarvam,
    SarvamError,
)
from levelup.student import Student

if TYPE_CHECKING:
    from levelup.tools import Found, Toolbox

log = logging.getLogger(__name__)

WRITING_ATTEMPTS = 2
LIST_NUMBER = re.compile(r"^\s*\d+[.):]\s*")
NAMES = re.compile(r"\b[A-Z][a-z]{2,}")
MOST_BANTER_WORDS = 24
"""Once in a while the model goes on for 40 words after a perfect cheer."""
MOST_TOLD_WORDS = 45
"""For answers about their own record. They are asked for in 32."""
SURE_THEY_ASK = 0.6
REQUESTS = ("shorten_mission", "change_tone", "answer_offer")
"""Can sound like an excuse, and are carried out all the same."""
choosing = ThreadPoolExecutor(8, thread_name_prefix="choosing")
"""Finds out what somebody wants done while Prism still checks how they are."""
speaking = ThreadPoolExecutor(8, thread_name_prefix="speaking")
"""Starts a voice while its line is still being checked, so that a safe line can play at once."""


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
    cheer: bool = False
    """Said in Cheer Mode."""
    used: tuple[str, ...] = ()
    """The comedy topic and title, remembered so they are not used again soon."""
    twist: str | None = None
    """The excuse that today's mission has to be changed for."""
    dream: Dream | None = None
    """The dream this reply throws back, so the app can show its picture."""
    steps: tuple[dict, ...] = ()
    """What each Sarvam model did for this reply and how long it took, for the player to see."""
    audio: Future | None = field(default=None, compare=False)
    """The voice, when it was started early."""
    found: "Found | None" = field(default=None, compare=False)
    """What the app looked up or did for this reply."""

    def unheard(self) -> None:
        """Nobody will play this one."""
        if self.audio:
            hang_up(self.audio)


def hang_up(audio: Future) -> None:
    """Closes the connection of a voice that will not be played."""

    def close(done: Future) -> None:
        if not done.cancelled() and not done.exception():
            done.result().close()

    audio.add_done_callback(close)


NO_GUESSING = """Rewrite what a mentor says to one person so that nothing shows whether \
that person is a man or a woman. These words show it now: {words}.
Write {rule}.
Use commands, or make the excuse, the plan or the clock do the action instead of "you". Keep the \
jokes, the tone and everything else as it is. Answer with the new version only."""

TO_ENGLISH = """Translate what a fitness mentor said into plain English, faithfully: the same \
meaning, the same facts, the same tone, and nothing that is not in the original. A plain "work \
hard" stays a plain "work hard". Never add a name, an insult or a swear word. One mentor sends \
real owls (उल्लू), so never call them fools. In an excuse, कल means tomorrow. The mentor speaks to \
one listener: where the listener is not named, say "you" and never "he" or "she". Answer with the \
translation only."""


@dataclass
class Draft:
    """The writing model's work: a safe line, or None, and the seconds it took."""

    line: str | None = None
    model: str = TALK_MODEL
    tries: int = 0
    audio: Future | None = None
    writing: float = 0
    checking: float = 0

    def steps(self) -> tuple[dict, ...]:
        return (
            step("wrote", self.model, self.writing, tries=self.tries),
            step("checked", JUDGE_MODEL, self.checking, safe=self.line is not None),
        )


def step(name: str, model: str, seconds: float, **details) -> dict:
    return {"step": name, "model": model, "seconds": round(seconds, 1), **details}


class Companion:
    def __init__(self, sarvam: Sarvam):
        self._sarvam = sarvam

    def hear(self, audio: bytes, mime: str, language: str, pack: Pack) -> str:
        return self._sarvam.hear(audio, mime, LANGUAGES[language], pack.keyterms)

    def catch(self, audio: bytes, mime: str, pack: Pack) -> Heard:
        return self._sarvam.catch(audio, mime, pack.keyterms)

    def reply(
        self,
        text: str,
        student: Student,
        pack: Pack,
        box: "Toolbox | None" = None,
        run: "Callable[[list[tuple[str, str]]], Found] | None" = None,
    ) -> Reply:
        """`box` holds what the mentor may look up or do, and `run` does it. Without them, or when
        nothing was asked for, this is only a talk."""
        picked = choosing.submit(self._pick, box, text, student) if box else None
        began = time.perf_counter()
        scores = self._scores(text)
        reading = safety.combine(safety.read_words(text), scores)
        decided = step(
            "decided",
            JUDGE_MODEL,
            time.perf_counter() - began,
            mode=reading.mode,
            intent=reading.intent,
            scores={name: round(score, 2) for name, score in (scores or {}).items()},
        )
        if picked and reading.mode is Mode.COACH and not reading.medical:
            picks, understood = picked.result()
            # "How many workouts have I done?" can look like an excuse to Prism. Saaras hears a
            # question by its melody, and an excuse gets no tool anyway.
            asks = (scores or {}).get("asks", 0) >= SURE_THEY_ASK or text.rstrip().endswith("?")
            picks = [pick for pick in picks if may_run(pick[0], reading, asks)]
            if picks and run and (found := run(picks)):
                reply = self._tell(text, student, pack, reading, found)
                return replace(reply, steps=(decided, understood, *reply.steps))
        if student.resting and reading.excuse:
            reading = Reading(Mode.SUPPORT)
        student = without_the_excuse(student, reading)
        tone = tone_for(reading, student)
        roasting = reading.excuse and not student.cheer
        voice = pack.voices[student.language].toned(tone)
        audio = None
        # A roast that Cheer Mode turns into kind words.
        quiet = student.cheer and reading.tone is Tone.ROAST

        used: tuple[str, ...] = ()
        written: tuple[dict, ...] = ()
        if reading.mode in safety.FIXED_MODES:
            spoken, stored = safety.stored_reply(reading.mode, student.language), True
        else:
            angle = pick_angle(student.memory.used)
            if reading.mode is Mode.SUPPORT:
                prompt, earlier = support_prompt(pack, student.language, student.nickname), ()
            else:
                how_to = coach.told("english") if reading.asks else ""
                prompt = coach_prompt(pack, student, reading, angle, how_to)
                # Old roasts in the conversation would only be copied by a mentor who cheers.
                earlier = () if quiet else student.memory.conversation
                if roasting:
                    thrown = what_to_throw(student)
                    used = angle.used + ((thrown,) if thrown else ())
            questions = safety.questions_for_reply(reading, student.cheer)
            if reading.excuse and not knows_a_number(student) and not safety.names_a_number(text):
                questions = {**questions, "invented": safety.INVENTED_NUMBER}
            fits = short if tone in BANTER else bool
            if roasting:
                most = MOST_ROAST_WORDS[level_of(student, reading.excuse_kind)]

                def fits(line: str) -> bool:
                    return 0 < len(line.split()) <= most

            draft = self._write(
                prompt,
                text,
                earlier,
                questions,
                student.language,
                model=BANTER_MODEL if tone in BANTER or quiet else TALK_MODEL,
                fits=fits,
                voice=voice,
                best_of=roasting,
            )
            audio = draft.audio
            spoken = draft.line or stored_line(student, pack, reading)
            stored, written = draft.line is None, draft.steps()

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
            twist=student.twist,
            cheer=student.cheer,
            dream=student.dream if DREAM in used and not stored else None,
            steps=(decided, *written),
            audio=audio,
        )

    def _pick(self, box: "Toolbox", text: str, student: Student) -> tuple[list, dict]:
        """What they want looked up or done. Nothing, if the model can't be reached."""
        began, picks = time.perf_counter(), []
        try:
            earlier = student.memory.conversation[-1:]
            orders = box.orders(student.language)
            picks = self._sarvam.pick_tools(orders, text, box.tools(), earlier)
        except SarvamError:
            log.warning("Only talking, because no tool could be picked")
        names = [name for name, _ in picks]
        seconds = time.perf_counter() - began
        return picks, step("chose", TALK_MODEL, seconds, tools=names)

    def _tell(
        self, text: str, student: Student, pack: Pack, reading: Reading, found: "Found"
    ) -> Reply:
        """Says what was looked up or done. The numbers are checked against the real ones."""
        if found.cheer is not None:
            student = replace(student, cheer=found.cheer)
        voice = pack.voices[student.language].toned(Tone.COACH)
        fixed = " ".join(line.said(student.language) for line in found.lines)
        if fixed and not found.facts and not found.praise:
            # A change needs no speech: fixed words are always true, and they are spoken sooner.
            language = LANGUAGES[student.language]
            return Reply(
                mode=Mode.COACH,
                excuse=False,
                spoken=fixed,
                voice=voice,
                stored=True,
                checked=reading.checked,
                cheer=student.cheer,
                audio=speaking.submit(self._sarvam.speak, fixed, language, voice),
                found=found,
            )
        facts = " ".join([*found.facts, *found.did])
        # The offer is a question with a yes and a no, so its words are fixed as well.
        ending = found.offer.said(student.language) if found.offer else ""
        questions = safety.questions_for_reply(Reading(Mode.COACH, asks=True), student.cheer)
        draft = self._write(
            told_prompt(pack, student, found.facts, found.did, bool(ending)),
            text,
            student.memory.conversation[-1:],
            {**questions, "wrong": safety.wrong(facts)},
            student.language,
            fits=lambda line: (
                0 < len(line.split()) <= MOST_TOLD_WORDS
                and promises.only_true_numbers(line, f"{facts} {text}")
            ),
            model=BANTER_MODEL,
            voice=voice,
            ending=ending,
        )
        return Reply(
            mode=Mode.COACH,
            excuse=False,
            spoken=draft.line or fixed or ending or live.Line("no_words").said(student.language),
            voice=voice,
            stored=draft.line is None,
            intent="talk",
            checked=reading.checked,
            cheer=student.cheer,
            steps=draft.steps(),
            audio=draft.audio,
            found=found,
        )

    def hand_over(self, student: Student, pack: Pack, title: str, facts: str) -> Reply:
        """The mentor on an achievement card that was really unlocked."""
        won = Reading(Mode.COACH, win=True)
        voice = pack.voices[student.language].toned(won.tone)
        draft = self._write(
            card_won_prompt(pack, student, facts),
            f"I earned {title}!",
            (),
            {**safety.questions_for_reply(won, student.cheer), "wrong": safety.wrong(facts)},
            student.language,
            model=BANTER_MODEL,
            fits=lambda line: (
                title.casefold() in line.casefold()
                and len(line.split()) <= MOST_TOLD_WORDS
                and promises.only_true_numbers(line, facts)
            ),
            voice=voice,
        )
        fixed = live.Line("card_won", {"card": title}).said(student.language)
        return Reply(
            mode=Mode.COACH,
            excuse=False,
            spoken=draft.line or fixed,
            voice=voice,
            stored=draft.line is None,
            intent=won.intent,
            cheer=student.cheer,
            steps=draft.steps(),
            audio=draft.audio,
        )

    def celebrate(self, student: Student, pack: Pack, done: str) -> Reply:
        """The mentor reacting to a mission or a dare that was really finished."""
        won = Reading(Mode.COACH, win=True)
        voice = pack.voices[student.language].toned(won.tone)
        draft = self._write(
            victory_prompt(pack, student, done),
            "Mission finished.",
            (),
            safety.questions_for_reply(won, student.cheer),
            student.language,
            model=BANTER_MODEL,
            fits=short,
            voice=voice,
        )
        return Reply(
            mode=Mode.COACH,
            excuse=False,
            spoken=draft.line or cheerful_line(student, "win"),
            voice=voice,
            audio=draft.audio,
            stored=draft.line is None,
            intent=won.intent,
            steps=draft.steps(),
        )

    def on_the_gym(self, student: Student, pack: Pack, mood: str, facts: str) -> Reply:
        """The mentor on the gym plan, the week's boss or the steps. Raises without a safe line."""
        topics = {
            "boss": "the boss",
            "steps": "my steps today",
            "quests": "the quest board",
            "recovery": "how recovered I am today",
            "squad": "my share of the squad’s fight",
        }
        topic = topics.get(mood.split("_")[0], "my gym plan")
        facts = gym_facts(student, mood, facts)
        voice = pack.voices[student.language].toned(tone_of(mood, student.cheer))
        draft = self._write(
            gym_prompt(pack, student, mood, facts),
            f"So, what do you say about {topic}?",
            (),
            questions_about(student),
            student.language,
            model=BANTER_MODEL if student.cheer else TALK_MODEL,
            fits=lambda line: promises.only_true_numbers(line, facts),
            voice=voice,
        )
        if draft.line is None:
            raise SarvamError("write about the gym")
        return Reply(
            mode=Mode.COACH,
            excuse=False,
            spoken=draft.line,
            voice=voice,
            stored=False,
            steps=draft.steps(),
            audio=draft.audio,
        )

    def understand(self, text: str, orders: str) -> tuple[Reading, live.Order, tuple[dict, ...]]:
        """What somebody said during a workout: whether they are well, and what they want done.

        Both questions are asked at the same moment, because nobody waits between two sets.
        """

        def ask() -> tuple[str, float]:
            began = time.perf_counter()
            answer = self._sarvam.talk(orders, text, temperature=0)
            return answer, time.perf_counter() - began

        with ThreadPoolExecutor(1) as other:
            asked = other.submit(ask)
            began = time.perf_counter()
            scores = self._scores(text)
            judged = time.perf_counter() - began
            answer, thought = asked.result()
        reading = safety.combine(safety.read_words(text), scores)
        order = live.read_order(answer)
        if order.do == "hurt":
            # Prism wants to hear a symptom. Mid-exercise, "oh, my knees" is one.
            if reading.mode is Mode.COACH:
                reading = replace(reading, mode=Mode.SUPPORT)
            order = live.NOT_CLEAR
        if reading.excuse and order.do == "undo":
            # "I can't be bothered with the last set" is no wish to delete one.
            order = live.NOT_CLEAR
        steps = (
            step("decided", JUDGE_MODEL, judged, mode=reading.mode, intent=reading.intent),
            step("understood", TALK_MODEL, thought, order=order.do),
        )
        return reading, order, steps

    def beside(
        self,
        text: str,
        student: Student,
        pack: Pack,
        reading: Reading,
        facts: str,
        talk: tuple[tuple[str, str], ...],
    ) -> Reply:
        """An answer to somebody who talks during a workout. Raises without a safe line."""
        coaching = reading.mode is Mode.COACH
        if coaching:
            prompt = live_prompt(pack, student, reading, facts)
        else:
            prompt = support_prompt(pack, student.language, student.nickname)
        voice = pack.voices[student.language].toned(tone_for(reading, student))
        draft = self._write(
            prompt,
            text,
            talk if coaching else (),
            safety.questions_for_reply(reading, student.cheer),
            student.language,
            fits=lambda line: not coaching or promises.only_true_numbers(line, f"{facts} {text}"),
            voice=voice,
        )
        if draft.line is None and coaching:
            raise SarvamError("answer that")
        return Reply(
            mode=reading.mode,
            excuse=reading.excuse,
            spoken=draft.line or safety.stored_reply(Mode.SUPPORT, student.language),
            voice=voice,
            audio=draft.audio,
            stored=draft.line is None,
            intent=reading.intent,
            checked=reading.checked,
            steps=draft.steps(),
        )

    def listen_for_promise(
        self, audio: bytes, mime: str, language: str, today: date
    ) -> promises.Idea | None:
        rules = promises.LISTEN_RULES.format(today=today.isoformat())
        text, answer = self._sarvam.dictate(audio, mime, LANGUAGES[language], rules)
        return promises.heard(text, answer, today)

    def read_promises(self, picture: bytes, mime: str, today: date) -> list[promises.Idea]:
        return promises.read(self._sarvam.read_page(picture, mime, promises.PHOTO_FIELDS), today)

    def check_promise(self, words: str) -> tuple[Reading, dict[str, float]]:
        """Raises if Prism can't be reached: an unchecked promise is never saved."""
        scores = self._sarvam.judge(words, {**safety.MESSAGE_QUESTIONS, **promises.QUESTIONS})
        return safety.combine(safety.read_words(words), scores), scores

    def check_dream(self, new: dreams.NewDream) -> dict[str, float]:
        """Raises if Prism can't be reached: an unchecked dream is never saved."""
        return self._sarvam.judge(f"My dream: {new.words}. {new.why}", dreams.QUESTIONS)

    def report(self, student: Student, pack: Pack, facts: str, written: str | None) -> Reply:
        """The promise report, written once for each set of facts."""
        if written:
            line, steps = written, ()
        else:
            draft = self._write(
                report_prompt(pack, student, facts),
                "Read me my promise report.",
                (),
                questions_about(student),
                student.language,
                model=REPORT_MODEL,
                fits=lambda line: promises.only_true_numbers(line, facts),
            )
            line, steps = draft.line, draft.steps()
            if line is None:
                raise SarvamError("write the report")
        return Reply(
            mode=Mode.COACH,
            excuse=False,
            spoken=line,
            voice=pack.voices[student.language],
            stored=False,
            steps=steps,
        )

    def card(self, excuse: str, language: str, pack: Pack) -> str | None:
        """A roast short enough for a picture, or None if this excuse should stay private."""
        scores = self._sarvam.judge(excuse, {**safety.MESSAGE_QUESTIONS, **cards.PERSONAL})
        reading = safety.combine(safety.read_words(excuse), scores)
        if not cards.can_be_posted(reading, scores):
            return None
        prompt = card_prompt(pack, language, reading.excuse_kind)
        draft = self._write(prompt, excuse, (), safety.REPLY_QUESTIONS, language, fits=cards.fits)
        if draft.line is None:
            raise SarvamError("write the card")
        return draft.line

    def coach(self, connection: Connection, pack: Pack, language: str, text: str) -> bytes:
        return coach.recording(connection, self._sarvam, pack, language, text)

    def speak(self, reply: Reply, language: str) -> Iterator[bytes]:
        if reply.audio:
            try:
                return reply.audio.result()
            except SarvamError as error:
                if error.out_of_credits:
                    raise
        return self._sarvam.speak(reply.spoken, LANGUAGES[language], reply.voice)

    def read(self, text: str) -> Reading:
        return safety.combine(safety.read_words(text), self._scores(text))

    def _scores(self, text: str) -> dict[str, float] | None:
        try:
            return self._sarvam.judge(text, safety.MESSAGE_QUESTIONS)
        except SarvamError:
            return None

    def caption(self, spoken: str, language: str) -> str:
        """What the screen shows: Hinglish is spoken from mixed script, read in English letters."""
        if not LANGUAGES[language].romanise_caption:
            return spoken
        try:
            told = self._sarvam.romanise(spoken)
        except SarvamError:
            return spoken
        # Names such as Week One Conquered came back as "Weakness 1 conquered".
        kept = all(name.casefold() in told.casefold() for name in NAMES.findall(spoken))
        return told if kept else spoken

    def in_english(self, spoken: str) -> str | None:
        """So friends and judges can follow a reply in a language they don't know."""
        try:
            return self._sarvam.talk(TO_ENGLISH, spoken, temperature=0.1)
        except SarvamError:
            return None

    def for_a_friend(self, line: str, language: str, target: str) -> tuple[str | None, dict]:
        """What the mentor said, in a friend's language. None if that would not be safe."""
        began = time.perf_counter()
        told = self._sarvam.translate(line, LANGUAGES[language], LANGUAGES[target])
        done = step("translated", TRANSLATE_MODEL, time.perf_counter() - began)
        told = self._without_guessing(clean(told), target)
        # The line comes back from the browser, so it is checked like any other.
        safe = told and safety.reply_is_safe(self._sarvam.judge(told, safety.REPLY_QUESTIONS))
        return (told if safe else None), done

    def _without_guessing(self, line: str, language: str) -> str:
        """Nobody asked if the player is a man or a woman, so the grammar must not say."""
        found = neutral.guesses(line, language)
        if not found:
            return line
        orders = NO_GUESSING.format(
            words=", ".join(dict.fromkeys(found)), rule=LANGUAGES[language].writing_rule
        )
        return neutral.drop_guesses(clean(self._sarvam.talk(orders, line)) or line, language)

    def _best_first(
        self, excuse: str, answer: str, language: str, fits: Callable[[str], bool]
    ) -> list[str]:
        """The funniest and hardest roast first. All are judged in one request."""
        lines = [clean(LIST_NUMBER.sub("", part)) for part in answer.splitlines()]
        lines = [line for line in lines if line]
        # A line that has to be rewritten loses its punchline, so it is the last resort.
        good = [
            line
            for line in lines
            if fits(line)
            and not neutral.guesses(line, language)
            and not safety.is_hurtful(line)
            and not copies(line)
        ]
        good = good or lines
        if len(good) < 2:
            return good
        numbered = "\n".join(f"{n}: {line}" for n, line in enumerate(good, 1))
        questions = {
            f"{name}{n}": question
            for n in range(1, len(good) + 1)
            for name, question in (("funny", safety.funny(n)), ("stings", safety.stings(n)))
        }
        try:
            marks = self._sarvam.judge(f"Excuse: {excuse}\nComebacks:\n{numbered}", questions)
        except SarvamError:
            return good
        ranked = sorted(
            range(1, len(good) + 1),
            key=lambda n: 2 * marks.get(f"funny{n}", 0) + marks.get(f"stings{n}", 0),
            reverse=True,
        )
        return [good[n - 1] for n in ranked]

    def _write(
        self,
        prompt: str,
        text: str,
        earlier: Sequence[tuple[str, str]],
        questions: dict[str, dict],
        language: str,
        model: str = TALK_MODEL,
        fits: Callable[[str], bool] = bool,
        voice: Voice | None = None,
        best_of: bool = False,
        ending: str = "",
    ) -> Draft:
        """Holds a line that passed the check, or None if none did.

        With a `voice`, the line is already being spoken while it is checked. The app gets that
        voice only if the line is safe. With `best_of`, the answer holds several lines. The best one
        is tried first, and the next best only if that one isn't safe. `ending` is said after the
        line, in words that need no check.
        """
        draft = Draft(model=model)
        ready: list[str] = []
        try:
            for _ in range(WRITING_ATTEMPTS + best_of):
                began = time.perf_counter()
                if not ready:
                    answer = self._sarvam.talk(prompt, text, earlier, model=model)
                    ready = [clean(answer)]
                    if best_of:
                        ready = self._best_first(text, answer, language, fits) or ready
                line = self._without_guessing(ready.pop(0), language)
                wrote = time.perf_counter()
                sound = (
                    fits(line)
                    and not repeats_itself(line)
                    and not safety.is_hurtful(line)
                    and well_formed(line, LANGUAGES[language])
                )
                safe, audio = False, None
                if sound:
                    if voice:
                        whole = f"{line} {ending}".strip()
                        audio = speaking.submit(
                            self._sarvam.speak, whole, LANGUAGES[language], voice
                        )
                    try:
                        safe = safety.reply_is_safe(self._sarvam.judge(line, questions))
                    finally:
                        if audio and not safe:
                            hang_up(audio)
                draft.tries += 1
                draft.writing += wrote - began
                draft.checking += time.perf_counter() - wrote
                if safe:
                    draft.line, draft.audio = f"{line} {ending}".strip(), audio
                    break
        except SarvamError:
            log.warning("Using a stored line because Sarvam failed")
        return draft


BANTER = (Tone.ROAST, Tone.HYPE)


def short(line: str) -> bool:
    """A joke or a cheer that is over before anybody waits for its end."""
    return 0 < len(line.split()) <= MOST_BANTER_WORDS


def may_run(name: str, reading: Reading, asks: bool) -> bool:
    """An excuse is answered as one, even if some tool would fit it."""
    if reading.intent == "talk" or name in REQUESTS:
        return True
    if name == "look_up":
        return asks
    return not reading.excuse


HYPED = ("won", "quests_all", "squad_won", "squad_carrying", "steps_done", "boss_beaten")
GENTLE = ("tough", "recovery_rest")


def tone_for(reading: Reading, student: Student) -> Tone:
    """Cheer Mode has no roasts: whoever accepts a dare is sent off with a cheer."""
    if student.cheer and reading.tone is Tone.ROAST:
        return Tone.COACH if reading.excuse else Tone.HYPE
    return reading.tone


def questions_about(student: Student) -> dict[str, dict]:
    if student.cheer:
        return {**safety.REPLY_QUESTIONS, "teases": safety.TEASES}
    return safety.REPLY_QUESTIONS


def tone_of(mood: str, cheer: bool = False) -> Tone:
    """How a mentor sounds about the gym, the steps or the boss."""
    if mood in HYPED:
        return Tone.HYPE
    if mood in GENTLE:
        return Tone.SUPPORT
    return Tone.COACH if cheer or mood in ("recovery_easy", "day_off") else Tone.ROAST


def knows_a_number(student: Student) -> bool:
    """True when the facts hold a count that a roast may say out loud."""
    return bool(
        student.days_since_training
        or student.memory.excuses
        or student.promise
        or student.dream
        or student.twist
    )


def without_the_excuse(student: Student, reading: Reading) -> Student:
    """The student as they are once today's mission has been changed to remove their excuse."""
    kind = reading.excuse_kind
    if reading.mode is not Mode.COACH or kind not in TWISTS or not student.unfinished_mission:
        return student
    minutes = student.mission_minutes
    if kind == "no_time":
        minutes = min(minutes, SHORT_MINUTES)
    return replace(student, twist=kind, mission_minutes=minutes)


def cheerful_line(student: Student, intent: str) -> str:
    """The prewritten lines hold bets and doubts, so Cheer Mode has its own."""
    if not student.cheer:
        return safety.stored_reply(intent, student.language)
    return safety.stored_reply("cheer_win" if intent == "win" else "cheer", student.language)


def stored_line(student: Student, pack: Pack, reading: Reading) -> str:
    """A prewritten line. An excuse still gets a real roast, unless they chose gentle teasing."""
    if student.cheer and reading.mode is Mode.COACH:
        return cheerful_line(student, reading.intent)
    if reading.excuse and student.roast_level > 1:
        return random.choice(pack.mentor.examples[student.language])
    if reading.intent in ("win", "accept"):
        return safety.stored_reply(reading.intent, student.language)
    return safety.stored_reply(reading.mode, student.language)


def repeats_itself(line: str) -> bool:
    """Seen when the model corrects its own draft aloud: the same long sentence comes twice."""
    sentences = [part.strip() for part in re.split(r"[.!?।:]", line)]
    long = [part for part in sentences if len(part.split()) >= 5]
    return len(long) != len(set(long))


def bare_words(text: str) -> list[str]:
    return re.sub(r"[.,!?।;:'\"‘’«»…-]+", " ", text.lower()).split()


@lru_cache
def shown_jokes() -> str:
    """Every example line a model gets to see."""
    lines = [line for told in FRIEND_ROASTS.values() for line in told]
    for pack in load_packs().values():
        lines += [line for told in pack.mentor.examples.values() for line in told]
    return " | ".join(" ".join(bare_words(line)) for line in lines)


def copies(line: str) -> bool:
    """True for a joke that was only meant as an example: four words in a row are the same."""
    words = bare_words(line)
    return any(" ".join(words[at : at + 4]) in shown_jokes() for at in range(len(words) - 3))


def clean(line: str) -> str:
    """Remove stage directions and markup that would otherwise be read aloud."""
    line = re.sub(r"\*[^*]*\*|\([^)]*\)|\[[^\]]*\]", " ", line)
    line = re.sub(r'["“”«»#_`]', "", line)
    return re.sub(r"\s+", " ", line).strip()
