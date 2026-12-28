# ruff: noqa: E501 - the prompts read better on long lines
"""Translate the app's own words with Sarvam, into frontend/public/text.

Only lines that are missing get translated, so corrections made by hand stay. A line that Sarvam
can't get right is left out, and the app shows it in English.

uv run python scripts/translate_app.py [language ...]
"""

import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import batched

from app_text import TEXT, every_line, slots

from levelup.coach import ALL_EXERCISES, instructions
from levelup.languages import LANGUAGES, SCRIPTS, well_formed
from levelup.neutral import guesses
from levelup.sarvam import Sarvam, SarvamError
from levelup.settings import get_settings

ORDERS = """You translate the screens of LEVELUP, a fitness game where a cheeky mentor pushes one \
player to exercise. Write {language}. It is what the app says to the player: short, warm, natural and \
grammatical, the way well-made Indian apps speak. Translate what the line means, never word for word.
{script}
Rules:
- Talk to the player as a friend, in the same informal way in every line.
- Never guess if the player is a man or a woman. That includes nouns for a person.
- The mentor, also called the rival, may be a man or a woman. Use the respectful form for them, \
and for whoever stands in {{name}} or {{mentor}}.
- Copy every slot in curly brackets exactly, such as {{name}}, and put it where the grammar needs it.
- Keep numbers as 0 to 9 and keep every number, unit and amount of time exactly right.
- Buttons and labels stay as short as the English.
- Safety advice keeps its exact meaning.
Each line is a number, a bar and the English. Notes at the end explain some of the lines.
Answer with the translations only: the number, one bar and the translation. Never repeat the English."""

CHECK = """You are the editor who checks translated screens of a fitness game before they are \
published. The translation must be {language}.
{script}
Each line is a number, the English and the draft, with bars between them. Notes at the end explain \
some of the lines. Look for a wrong meaning, a wrong number or time, a word left out, \
clumsy or unnatural grammar, formal address to the player, and anything that shows if the player \
is a man or a woman. Copy slots such as {{name}} exactly.
Answer with every line: the number, one bar and only the final translation, corrected where needed."""

SCRIPT = """Write every word in the {name} script. Borrowed English words such as mission, workout, \
mentor and badge stay the everyday words they are, written like this: {words}. Only these stay in \
English letters: LEVELUP, XP, Sarvam, AI, Dream Wall, names of people, ranks and AI models, Naruto, Avengers, Harry Potter \
and file types."""
BORROWED = {
    "hindi": "मिशन, वर्कआउट, मेंटर, बैज",
    "telugu": "మిషన్, వర్కౌట్, మెంటర్, బ్యాడ్జ్",
    "tamil": "மிஷன், ஒர்க்அவுட், மென்டர், பேட்ஜ்",
    "kannada": "ಮಿಷನ್, ವರ್ಕೌಟ್, ಮೆಂಟರ್, ಬ್ಯಾಡ್ಜ್",
    "malayalam": "മിഷൻ, വർക്കൗട്ട്, മെന്റർ, ബാഡ്ജ്",
    "marathi": "मिशन, वर्कआउट, मेंटर, बॅज",
    "bengali": "মিশন, ওয়ার্কআউট, মেন্টর, ব্যাজ",
    "gujarati": "મિશન, વર્કઆઉટ, મેન્ટર, બેજ",
    "punjabi": "ਮਿਸ਼ਨ, ਵਰਕਆਊਟ, ਮੈਂਟਰ, ਬੈਜ",
    "odia": "ମିଶନ, ୱାର୍କଆଉଟ୍, ମେଣ୍ଟର, ବ୍ୟାଜ୍",
}
HINGLISH = (
    "casual Hinglish in English letters only, as young people in India text each other, such as "
    "'Aaj ka mission ready hai'. Always tum, never aap or tu. Write commands (utho, karo) and "
    "'tumne ... kiya' sentences, because rahe ho, rahi ho, karte ho and karoge show if someone is a "
    "man or a woman"
)
# Words that may stay in English letters in every language.
KEPT = set(
    "LEVELUP XP Sarvam AI Dream Wall Naruto Avengers Harry Potter Captain Goro VANTA Professor Quill "
    "Academy Student Kage Level Recruit Earth Defender First Year Champion JPEG PNG MB WebM MP OGG "
    "WAV K min Kedarkantha s Content Studio".split()
)
# Formal ways to say "you". The mentor and the player are on first-name terms.
FORMAL = {
    "hinglish": r"\b(aap|aapk[aeio]|aapko|kijiye|dijiye|kariye)\b",
    "hindi": r"(?<!\S)(आप|आपक[ाीे]|आपको|आपने|कीजिए|दीजिए)(?!\S)|(?<!ल)(?<!ह)िए(?=[\s।.,!?]|$)",
    "telugu": r"మీరు|మీకు|(?<!\S)మీ(?!\S)|మిమ్మల్ని|(?<!ను)ండి(?=[\s.,!?]|$)",
    "marathi": r"तुम्ही|तुमच|तुम्हाला",
    "bengali": r"আপনি|আপনা",
    "gujarati": r"(?<!\S)(તમે|તમાર\S*|તમને)(?!\S)",
    "punjabi": r"ਤੁਸੀਂ|ਤੁਹਾਡ|ਤੁਹਾਨੂੰ",
    "odia": r"ଆପଣ",
    "tamil": r"ீங்க|உங்க|[ுிைோ]ங்க(?=[\s.,!?:;]|$)",
    "kannada": r"ನೀವು|ನಿಮ್ಮ|ನಿಮಗೆ",
    "malayalam": r"നിങ്ങ",
}

# What the English alone does not tell a translator.
NOTES = {
    "Your last workout felt easy": "title: how the player rated the last workout",
    "Your last workout felt too hard": "title: how the player rated the last workout",
    "Your last stretch felt easy": "title: how the player rated the last stretching session",
    "Your last stretch felt too hard": "title: how the player rated the last stretching session",
    "So each round is now {work} seconds, with {rest} seconds of rest.": "a round is one turn of an exercise",
    "Achievement unlocked": "headline when the player has earned a collectible card",
    "Achievement cards": "heading: collectible cards for milestones",
    "Daily quests": "heading: the player's habits for today, shown as quests in a game",
    "easy": "how hard a quest is, one word",
    "medium": "how hard a quest is, one word: between easy and hard",
    "hard": "how hard a quest is, one word",
    "Morning": "part of the day, not a greeting",
    "Afternoon": "part of the day, not a greeting",
    "Evening": "part of the day, not a greeting",
    "Missed": "small label: a quest that was planned for that day and not done",
    "Planned": "small label: a quest that is planned for a day to come",
    "Other days": "heading: habits that are not planned for today but for other days",
    "Quest done": "small label: this quest was finished",
    "Open {name}": "button: show everything about the habit called name",
    "{name}: done": "a box to tick: the habit called name is done",
    "Go and do it": "button: go to the screen where this can be done",
    "Best run": "label above a number: the most days in a row",
    "Days in a row": "label above a number",
    "Consistency": "label above a percentage: how often the player did what was planned",
    "Star": "a small picture to choose", "Book": "a small picture to choose",
    "Apple": "a small picture to choose: the fruit", "Sun": "a small picture to choose",
    "Toothbrush": "a small picture to choose", "Heart": "a small picture to choose",
    "Leaf": "a small picture to choose", "Broom": "a small picture to choose: for cleaning",
    "Coin": "a small picture to choose: for saving money",
    "Less phone": "a small picture to choose: use the phone less",
    "Complete days": "a kind of card: days on which every quest was done",
    "{n} complete days": "big words on a card: days on which every quest was done; keep it very short",
    "Every quest done. The day is yours!": "cheering: everything for today is finished",
    "{n} complete day.": "one day on which every quest was done",
    "{n} complete days.": "days on which every quest was done",
    "Reward": "label: what a quest pays",
    "Week by week": "heading above bars, one for each week",
    "Habit streak": "a kind of card: days in a row with a habit kept",
    "Hydration": "a kind of card: drinking enough water",
    "Special challenges": "a kind of card: hard challenges that were won",
    "Day one": "big words on a card: the first day",
    "{n}-day streak": "big words on a card: that many days in a row; keep it very short",
    "{n} training days": "big words on a card: days with exercise; keep it very short",
    "{n} walking days": "big words on a card: days with enough walking; keep it very short",
    "{n} water days": "big words on a card: days on which they drank enough water; keep it very short",
    "{n} recovery days": "big words on a card: days with good rest; keep it very short",
    "{n} challenge won": "big words on a card; keep it very short",
    "{n} challenges won": "big words on a card; keep it very short",
    "Keep going, Champion!": "Champion is what the app calls the player, man or woman",
    "Story": "a picture size: for an Instagram or WhatsApp Story",
    "Square": "a picture size: a square post",
    "Sticker": "a picture size: a sticker without a background",
    "Picture for": "label above the choice of Story, Square or Sticker",
    "Locked": "on a card that has not been earned yet",
    "Next card, {n} of {total}": "button: show the next card",
    "I unlocked {title} in LEVELUP.": "the player tells friends about the card called title; must not show if they are a man or a woman",
    "Nobody sees this card until you send it.": "the card is private until the player shares it",
    "What people say": "heading above feedback that players wrote about the game",
    "Previous note": "button: the feedback message before this one",
    "Next note": "button: the feedback message after this one",
    "Write feedback": "button: tell the maker of the game what you think of it",
    "Send feedback": "button: send what you wrote about the game",
    "Your feedback": "label of the box where the player writes about the game",
    "Something I like": "answer to: what is your feedback about",
    "Something is broken": "answer to: what is your feedback about; a fault in the app",
    "What is it about?": "what the feedback is about",
    "May be shown in public": "small note: this feedback may be shown to everybody",
    "Delete: {words}": "button: delete the feedback that says words",
    "Write another": "button: write one more feedback message",
    "Let {name} chase you": "heading: allow the mentor {name} to keep reminding you with notifications",
    "Prove it. {n} seconds": "button: exercise for that many seconds now, to prove the mentor wrong",
    "Set a goal": "small label: choose how many steps to walk each day",
    "Gym visit": "a place in the menu: show that you are at the gym",
    "Take a photo": "small label: prove a gym visit with a photo",
    "Pin a dream": "small label: put a picture of a dream on the wall",
    "{n} dream": "how many dreams are on the wall",
    "{n} dreams": "how many dreams are on the wall",
    "Remind me": "button: turn on notifications",
    "The call": "the first reminder of the day: the mentor calls the player to train",
    "The nagging": "the second reminder of the day: the mentor nags",
    "Last call": "the last reminder of the day",
    "Sent. Send another": "button, after one test notification was sent",
    "Midnight is close, and so is your rival’s point.": "at midnight the rival gets a point",
    "Walk.": "a short order to start walking",
    "End the walk": "button: stop counting this walk",
    "Take the bet": "button: the mentor bet that the player fails; the player accepts the bet",
    "{name} counted too": "the mentor {name} counted the player's steps as well",
    "Count your steps": "heading of the step counter",
    "of {goal} steps": "follows a big number: 3240 of 7500 steps",
    "This week’s walk": "heading: the weekly walking challenge",
    "Mission partly done": "a hit on the weekly boss: part of a mission was finished",
    "Attack with a mission": "button: do a mission, which hurts the weekly boss",
    "Attack at the gym": "button: do a gym workout, which hurts the weekly boss",
    "Hits this week": "heading: attacks that landed on the boss",
    "Strongest hitters this week": "heading of the leaderboard: players by damage to the boss",
    "{name} is down": "the boss {name} has been beaten",
    "Last week: it got away.": "the boss was not beaten last week",
    "Beaten. It crawls back on Monday.": "the boss was beaten this week",
    "{n} days left. {xp} XP if you win.": "the fight against the boss",
    "How to play": "title of a video that explains the game",
    "You do": "answer to 'Your excuses get no mercy': you, the person, do get mercy",
    "Main": "name of the main menu",
    "Home": "tab: the first screen",
    "Journey": "tab: the four-day journey",
    "Train": "tab: go and exercise",
    "Mentor": "tab: talk to the mentor",
    "You": "the player, in a menu and beside a score",
    "Day": "label above a number: which day it is",
    "Close": "button: close this window",
    "Hear {mentor} in {language}": "button: play the mentor's voice in that language",
    "Something more creative": "an excuse of some other kind",
    "None on record. Your mentor finds this suspicious.": "no excuses yet; a joke",
    "The weather can’t help you": "title: bad weather is no excuse, the mission is indoors",
    "Enjoys your slump a little too much": "about a mentor style",
    "Your real life is your main quest.": "the slogan of the game",
    "Opens on {date}, once the Day {n} workout is done.": "a locked day, both must be true",
    "Forgotten": "after a button: the mentor's memory has been cleared",
    "Trained": "label above a number: days exercised",
    "Skipped": "label above a number: days missed",
    "Done": "button that closes a window",
    "Start": "button: begin the exercise",
    "Fight": "button: start today's workout, shown as a fight against a boss; one short, punchy word",
    "Round {n}": "small label on a fight poster: round 13 of a boxing match, not an exercise",
    "{n} win": "score on a fight poster: days on which the player trained; two words",
    "{n} wins": "score on a fight poster: days on which the player trained; two words",
    "{n} loss": "score on a fight poster: days on which the player did not train; two words",
    "{n} losses": "score on a fight poster: days on which the player did not train; two words",
    "Stop": "button: stop the sound",
    "Carry on": "button: continue after a pause",
    "Share": "button: send a picture to friends",
    "Back": "part of the body: the back",
    "Go back": "button: previous question",
    "Next": "button: next question",
    "Common": "how rare a badge is",
    "Uncommon": "how rare a badge is",
    "Rare": "how rare a badge is",
    "Epic": "how rare a badge is",
    "Legendary": "how rare a badge is",
    "Hard": "how the workout felt",
    "Easy": "how the workout felt",
    "Too hard": "how the workout felt",
    "Very easy": "how the workout felt",
    "Just right": "how the workout felt",
    "Last longer": "a goal: more stamina",
    "Loosen up": "a goal: more flexible",
    "Get stronger": "a goal",
    "Just get moving": "a goal: any movement at all",
    "Dares": "challenges the player accepted from the mentor",
    "a fan project": "small print on a picture",
    "once": "one time",
    "twice": "two times",
    "This hurts": "button to press when something hurts during exercise",
    "Your shelf is waiting": "the shelf for badges is still empty",
    "{name} is checking the log twice.": "the mentor can't believe the player finished",
    "New here?": "for someone without an account",
    "Seated marches": "marching while sitting on a chair",
    "{name} at {xp} XP": "the rank or item called name needs that many XP in all",
    "{name} at {xp} XP and {weeks} steady weeks (you have {have})": "what the next rank needs; have = how many steady weeks the player has so far",
    "Next: {name} in {xp} XP. It will stand beside you.": "the next item comes after that many more XP",
    "{name}, earned": "the item called name has been earned",
    "{done} of {total}": "progress, such as 2 out of 5",
    "{done} of {total} missions": "progress: that many out of all the missions",
    "{done} of {total} missions done": "progress: that many out of all the missions",
    "{done} of {total} badges earned": "progress: that many out of all the badges",
    "{earned} of {total} XP earned": "progress: that much out of all the XP",
    "Question {step} of {last}": "progress through a short form",
    "{objective} for {xp} XP": "a challenge and its reward",
    "{rank}. {you} to you, {rival} to {name}.": "the score: you = the player's points, rival = the points of name",
    "You: {heard}": "the player said: heard",
    "Reading your handwriting. This can take half a minute.": "30 seconds, not half an hour",
    "What you promised beside what you did in the last seven days, read out by {name}.": "name compares the promise with what the player really did",
    "Waiting {n} day": "the dream has been waiting for that long",
    "Waiting {n} days": "the dream has been waiting for that long",
    "All square. Finish today’s mission and you score. Skip it and your rival does.": "the scores are equal right now",
    "Anything to go easy on?": "is any part of your body sore",
    "Keep it. {minutes} minutes": "button: keep your promise now, with a workout that long",
    "Keep it": "button: do not delete",
    "Prove it. {minutes} minutes": "button: start a workout to prove the mentor wrong",
    "You said “watch me” on {accepted} and kept your word on {kept}.": "accepted = '3 days', kept = a number of days",
    "You rested on {days} when you needed to. That counts as training well.": "days = '3 days'",
    "{model} wrote down your promise without the ums and changes of mind.": "the AI model removed hesitations",
    "{model} heard {sign}, {score}% sure.": "sign = such as 'an excuse'",
    "{model} could not be reached, so the danger word lists decided.": "a fixed list of danger words was used instead",
    "Zero mercy. Will call you lazy to your face. 18 and over": "about a roast level; 'lazy' must not show gender",
    "“I’ll do it later”": "an excuse the player often uses",
    "13 to 17": "age",
    "18 or over": "age",
    "Jokes off.": "no jokes this time",
    "Finding your mentor": "loading message",
    "Opening the gate": "loading message",
    "Saving": "loading message",
    "Creating your character": "loading message",
    "Pinning it": "loading message",
    "Checking it": "loading message",
    "I promise": "button: make the promise",
    "By when, if there’s a date": "label for an optional date",
    "Try “I’ll exercise four days a week and run a 5K by March.”": "an example of what to say",
    "best run of days": "label: the longest streak of training days",
    "minutes trained": "label under a number",
    "Bring back the full mission": "button: undo the shorter mission",
    "Your excuse changed the mission": "because of the excuse the mission was replanned",
    "Start the mission before you finish it.": "error: it has not been started yet",
    "The picture couldn’t be drawn.": "error",
    "Forget it all, my promise and dreams too": "button: delete everything the mentor remembers about me",
    "a finished workout": "what the AI noticed",
    "distress": "what the AI noticed: emotional distress",
    "an emergency": "what the AI noticed",
    "an excuse": "what the AI noticed",
    "self-doubt": "what the AI noticed",
    "an accepted dare": "what the AI noticed",
    "Swap": "button: do another exercise instead of this one",
    "Remove": "button: take this exercise out of the plan",
    "Change": "button: correct a set that was logged",
    "From": "label: the lowest number of repetitions",
    "To": "label: the highest number of repetitions",
    "{low} to {high}": "a range of numbers, such as 8 to 12",
    "{sets} × {range} reps": "such as 3 × 8 to 12 repetitions",
    "{sets} × {range} seconds": "such as 3 × 20 to 40 seconds",
    "Set {n}": "one of the sets of an exercise, such as set 2",
    "Sets": "how many sets of an exercise",
    "Rest": "a break between two sets",
    "Record": "a personal best",
    "Push": "gym day for pushing muscles: written as at an Indian gym, like the English word",
    "Pull": "gym day for pulling muscles: written as at an Indian gym, like the English word",
    "Legs": "the leg muscles, and the name of a gym day",
    "Push, pull, legs": "a way to divide a gym week, known by its English name",
    "Upper body": "name of a gym day",
    "Lower body": "name of a gym day",
    "Full body A": "name of a gym day",
    "Full body B": "name of a gym day",
    "of {n} sets": "small label under a number, as in '12 of 18 sets'",
    "Say it again, worse": "button: roast me again, harder",
    "Hear the verdict": "button: hear what the mentor thinks of my gym plan",
    "Habits": "things to do on most days, such as drinking water",
    "Today": "heading of the list of things to do today",
    "All done": "small label: everything on today's list is done",
    "{n} times": "how often in one day, such as 3 times",
    "{done} of {need}": "progress: that many out of that many",
    "This week: {done} of {need}.": "a habit was done that many times out of the planned ones",
    "You kept it.": "the habit was kept for the whole week",
    "Planned for {days}.": "days = such as Mon, Wed, Fri",
    "Meditate": "a habit: sit still and breathe",
    "Stretch": "a habit: loosen the muscles",
    "Exercise": "a habit: train the body",
    "Take a walk": "a habit",
    "Drink water": "a habit",
    "Sleep enough": "a habit",
    "Roast Mode": "name of a setting: the mentor teases you; keep Roast Mode as in English, in the right script",
    "Cheer Mode": "name of a setting: the mentor cheers you on; keep Cheer Mode as in English, in the right script",
    "Surprise Me": "name of a setting: the app picks between teasing and cheering",
    "How should {name} talk to you?": "name = the mentor; choose the mentor's style",
    "Teases what you do and what you put off": "about a mentor style: it jokes about skipped exercise",
    "When?": "on which days",
    "Not done yet": "today's task is still open",
    "{n} min, or {name} at the gym": "a short workout at home, or the gym workout called name",
    "Your day off. Only if you feel like it.": "no training is planned today",
    "Yes, remove it": "button: yes, delete this habit",
    "Hear how": "button: hear how to do the exercise",
    "Hands-free workout": "the player talks to the phone and never touches it",
    "Hands-free, with music": "a switch: talk to the phone instead of touching it, while music plays",
    "Hands-free": "button: start the workout; the player talks to the phone and never touches it",
    "Go hands-free": "button: from now on talk to the phone instead of touching it",
    "Turn hands-free off": "button: stop listening to the player",
    "Listen to your mentor": "on a button while the mentor is explaining something out loud",
    "Say “next”, “pause”, “how do I do this?”, “how much is left?” or “change the music”.": "words the player can say out loud to the app; give them in the player's own language",
    "{name} is still open": "the workout called name was started and not finished",
    "{name} is still open. Your sets are saved.": "the workout called name was started and not finished",
    "{name} is done for today.": "the workout called name is finished",
    "Gym: {name}": "name = the next gym workout, such as Push",
    "Core": "the muscles of the belly and lower back",
    "Back to my plan": "button: return to the plan",
    "Next up": "this day of the plan comes next",
    "minutes": "small label under a number",
    "kg": "kilograms",
    "Not now": "button: leave without training",
    "Less": "button that lowers a number",
    "More": "button that raises a number",
    "Never, or long ago": "answer to: have you trained with weights",
    "For a few months": "answer to: have you trained with weights",
    "For a year or more": "answer to: have you trained with weights",
    "Lose fat": "a goal",
    "Nothing at all is fine. The floor is free.": "no equipment is needed; the floor costs nothing",
    "How hard was that?": "how difficult was the workout",
}
NAMES = {exercise.name for exercise in ALL_EXERCISES}
GYM_NAME = (
    "exercise name: write it the way people say it at an Indian gym, usually the English words"
)
MODEL = "gemma4"
"""On Sarvam's Token Factory. It kept meanings that Sarvam 105B lost in lines this short."""
AT_A_TIME = 15
TRIES = 5


# The Devanagari patterns in backend/languages don't see Hinglish in English letters.
GENDERED = re.compile(
    r"\b(\w+te ho|\w+ti ho|rah[ei] ho|\w+og[ei]|\w+ung[ai]|\w+t[ai] ho+n|raha hoon|rahi hoon"
    r"|tum (aaye|gaye|ruke)|gaye ho|khade ho|hue ho|bano ge|naye ho|naya hoon)\b",
    re.IGNORECASE,
)


def fault(english: str, line: str, language: str) -> str:
    """Why a translation can't be used, or nothing if it can."""
    words = re.sub(r"\{\w+\}", "", line)
    if slots(line) != slots(english) or "{" in words or "}" in words:
        return f"use exactly these slots: {' '.join(slots(english)) or 'none'}"
    if formal := re.search(FORMAL[language], line):
        return f"{formal[0]} is formal; speak to a friend"
    if showing := guesses(line, language):
        return f"{showing[0]} shows if the player is a man or a woman"
    if stray := re.search(r"[^\w\s\u0900-\u0d7f\u200c\u200d.,!?:;·×/%()“”‘’'\"…–-]", words):
        return f"leave out {stray[0]}"
    if (
        re.sub(r"\D", "", words) != re.sub(r"\D", "", re.sub(r"\{\w+\}", "", english))
        or not words.isascii()
        and re.search(r"[^\D0-9]", words)
    ):
        return "keep the same numbers, written with 0 to 9"
    if len(line) > 15 + 2 * len(english):
        return "too long"
    if language == "hinglish":
        if showing := GENDERED.search(line):
            return f"{showing[0]} shows if the player is a man or a woman"
        return (
            ""
            if words.isascii() or not re.search(r"[\u0900-\u0d7f]", words)
            else "English letters only"
        )
    latin = sorted(set(re.findall("[A-Za-z]+", words)) - KEPT)
    if latin:
        return f"write {', '.join(latin)} in the right script"
    return "" if well_formed(words, LANGUAGES[language]) else "a letter is from the wrong script"


def ask(
    sarvam: Sarvam, language: str, lines: tuple[str, ...], refused: dict[str, str]
) -> dict[str, str]:
    """A draft of each line, then a second look at all of them. Lines that break a rule are dropped."""
    if language == "hinglish":
        rule, script = HINGLISH, "No Devanagari anywhere."
    else:
        rule = LANGUAGES[language].writing_rule.replace(" Common English words such as", "")
        rule = rule.replace(" phone or workout may stay in English letters.", "")
        name = SCRIPTS[LANGUAGES[language].code].title()
        script = SCRIPT.format(name=name, words=BORROWED[language])

    def answers(orders: str, rows: list[str]) -> dict[str, str]:
        while True:
            try:
                answer = sarvam.talk(
                    orders.format(language=rule, script=script),
                    "\n".join(rows),
                    longest=4000,
                    model=MODEL,
                    temperature=0.2,
                )
                break
            except SarvamError as error:
                if error.out_of_credits:
                    raise
                time.sleep(8)
        found = {}
        for row in answer.splitlines():
            number, bar, text = row.partition("|")
            if bar and number.strip().isdigit() and 0 < int(number) <= len(lines):
                line = lines[int(number) - 1]
                parts = [re.sub(r"\s*\[.*?\]\s*", "", part).strip() for part in text.split("|")]
                text = next((part for part in parts if part not in ("", line)), "")
                found[line] = re.sub(r"\d", lambda digit: str(int(digit[0])), text)
        return found

    notes = []
    for number, line in enumerate(lines, 1):
        known = GYM_NAME if line in NAMES else NOTES.get(line)
        if about := "; ".join(part for part in (known, refused.get(line)) if part):
            notes.append(f"Note on {number}: {about}")
    asked = [f"{number}|{line}" for number, line in enumerate(lines, 1)]
    draft = answers(ORDERS, [*asked, "", *notes, script])
    drafts = [f"{row}|{draft.get(line, '')}" for row, line in zip(asked, lines, strict=True)]
    final = answers(CHECK, [*drafts, "", *notes, script])
    good = {}
    for line in lines:
        for text in (final.get(line), draft.get(line)):
            if not text or line in good:
                continue
            if why := fault(line, text, language):
                refused[line] = f"an earlier try, {text}, was refused: {why}"
            else:
                good[line] = text
    return good


def translate(language: str) -> None:
    path = TEXT / f"{language}.json"
    done = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    how = {}
    if language != "hinglish":
        spoken = instructions(language)  # checked by hand when the talking coach was made
        how = {exercise.how: spoken[exercise.name] for exercise in ALL_EXERCISES}
    done = how | done
    lines = every_line()
    done = {line: text for line, text in done.items() if not fault(line, text, language)}
    names = [line for line in lines if set(re.findall("[A-Za-z]+", line)) <= KEPT]
    done |= {line: line for line in names}
    refused: dict[str, str] = {}
    sarvam = Sarvam(get_settings().sarvam_api_key)
    for attempt in range(TRIES):
        missing = [line for line in lines if line not in done]
        # A line that keeps failing gets more attention on its own.
        jobs = list(batched(missing, AT_A_TIME if attempt < 2 else 1))
        with ThreadPoolExecutor(2) as workers:
            for found in workers.map(lambda job: ask(sarvam, language, job, refused), jobs):
                done |= found
    TEXT.mkdir(parents=True, exist_ok=True)
    if language == "hinglish":  # it says short labels such as "Settings" in English anyway
        done = {line: line for line in lines if len(line.split()) <= 4} | done
    kept = {line: done[line] for line in lines if line in done}
    path.write_text(json.dumps(kept, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(
        language,
        len(kept),
        "of",
        len(lines),
        *(f"\n  {x}\n    {refused.get(x)}" for x in lines if x not in kept),
    )


if __name__ == "__main__":
    for name in sys.argv[1:] or [name for name in LANGUAGES if name != "english"]:
        translate(name)
