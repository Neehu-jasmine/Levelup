"""Record the short mentor clips on the landing page. Only needed when a voice or line changes.

uv run python scripts/make_samples.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from levelup.languages import LANGUAGES
from levelup.packs import load_packs
from levelup.sarvam import Sarvam
from levelup.settings import BACKEND_DIR, get_settings

SAMPLES = {"naruto": ("telugu", 1), "avengers": ("english", 0), "harry_potter": ("hinglish", 0)}
OUTPUT = BACKEND_DIR.parent / "frontend" / "public" / "voices"

if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    sarvam = Sarvam(get_settings().sarvam_api_key)
    for slug, (language, index) in SAMPLES.items():
        pack = load_packs()[slug]
        line = pack.mentor.examples[language][index]
        audio = b"".join(sarvam.speak(line, LANGUAGES[language], pack.voices[language]))
        (OUTPUT / f"{slug}.mp3").write_bytes(audio)
        print(f"{slug}: {line}")
