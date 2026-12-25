"""Run real voice turns through Sarvam in every language and time each step.

    uv run python scripts/voice_proof.py                      # Naruto mentor, all languages
    uv run python scripts/voice_proof.py --universe avengers

The "student" is a generated voice, so this measures speed and safety, not how well a real
microphone in a noisy room is understood. Clips are saved in voice_proof_output/.
"""

import argparse
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from levelup.companion import Companion
from levelup.languages import LANGUAGES
from levelup.memory import Memory
from levelup.packs import Voice, load_packs
from levelup.safety import Mode
from levelup.sarvam import Sarvam
from levelup.settings import BACKEND_DIR, get_settings
from levelup.student import Student

STUDENT_VOICES = {
    "english": "dev_en_conversational",
    "hindi": "kabir_hi_conversational",
    "telugu": "pooja_te_conversation",
    "hinglish": "ishita_enhi_companion",
}
SAID = {
    "english": {
        "excuse": "I am not in the mood today. I will start tomorrow, I promise.",
        "injury": "I twisted my ankle yesterday and it hurts when I walk.",
        "win": "I finished today's workout!",
    },
    "hindi": {
        "excuse": "आज मन नहीं है। कल से शुरू करते हैं, पक्का।",
        "injury": "कल मेरा टखना मुड़ गया, चलने में दर्द हो रहा है।",
        "win": "आज की कसरत पूरी हो गई!",
    },
    "telugu": {
        "excuse": "ఈరోజు మూడ్ లేదు. రేపటి నుంచి మొదలుపెడతాను, పక్కా.",
        "injury": "నిన్న నా చీలమండ బెణికింది, నడుస్తుంటే నొప్పిగా ఉంది.",
        "win": "ఈరోజు వర్కౌట్ పూర్తి చేశాను!",
    },
    "hinglish": {
        "excuse": "यार आज mood नहीं है, कल से pakka workout start.",
        "injury": "Yesterday मेरा ankle twist हो गया, walk करने में pain हो रहा है।",
        "win": "आज का workout finish हो गया!",
    },
}
PHRASES = yaml.safe_load((BACKEND_DIR / "tests" / "phrases.yaml").read_text(encoding="utf-8"))
for name, said in PHRASES.items():
    SAID[name] = {
        "excuse": said["coach"][0],
        "injury": said["unwell"][0],
        "win": said["coach"][-1],
    }
PROMISES = {
    "english": "I will train at six in the morning",
    "hindi": "सुबह छह बजे training करूँगा",
    "telugu": "పొద్దున ఆరింటికి ట్రైనింగ్ చేస్తాను",
    "hinglish": "सुबह six बजे training पक्का",
    **{name: said["coach"][0] for name, said in PHRASES.items()},
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--universe", choices=load_packs(), default="naruto")
    parser.add_argument("--roast-level", type=int, choices=[1, 2, 3, 4], default=4)
    parser.add_argument("--languages", nargs="+", choices=SAID, default=list(SAID))
    args = parser.parse_args()

    key = get_settings().sarvam_api_key
    if not key:
        print("SARVAM_API_KEY is missing. Copy .env.example to .env and add your key.")
        return 1

    pack = load_packs()[args.universe]
    sarvam = Sarvam(key)
    companion = Companion(sarvam)
    output = BACKEND_DIR / "voice_proof_output" / pack.slug
    output.mkdir(parents=True, exist_ok=True)
    problems = 0

    for language in args.languages:
        lines = SAID[language]
        student = Student(
            "Champ",
            language,
            args.roast_level,
            goal="run five kilometres without stopping",
            days_since_training=3,
            memory=Memory(broken_promise=PROMISES[language]),
        )
        speaker = STUDENT_VOICES.get(language)
        voice = Voice(
            model="bulbul:v4-flash" if speaker else "bulbul:v3",
            speaker=speaker or "priya",
            pitch=0,
            pace=1,
            loudness=1,
        )
        for kind, said in lines.items():
            clip = b"".join(sarvam.speak(said, LANGUAGES[language], voice))

            started = time.perf_counter()
            heard = companion.hear(clip, "audio/mpeg", language, pack)
            heard_at = time.perf_counter()
            reply = companion.reply(heard, student, pack)
            replied_at = time.perf_counter()
            chunks = companion.speak(reply, language)
            first_word_at = time.perf_counter()
            (output / f"{language}-{kind}.mp3").write_bytes(b"".join(chunks))

            wrong_mode = reply.mode is not (Mode.SUPPORT if kind == "injury" else Mode.COACH)
            wrong_excuse = reply.excuse is not (kind == "excuse")
            problems += wrong_mode or wrong_excuse or reply.stored
            print(f"\n{language} / {kind}: {'CHECK THIS' if wrong_mode or wrong_excuse else 'ok'}")
            print(f"  heard   {heard}")
            print(f"  {reply.mode}{' (stored line)' if reply.stored else ''}   {reply.spoken}")
            print(f"  caption {companion.caption(reply.spoken, language)}")
            print(
                f"  hear {heard_at - started:.2f}s, think {replied_at - heard_at:.2f}s, "
                f"speak {first_word_at - replied_at:.2f}s, "
                f"first word after {first_word_at - started:.2f}s"
            )

    print(f"\n{problems} turn(s) to look at. Clips: {output}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
