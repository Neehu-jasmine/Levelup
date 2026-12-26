"""Dub a LEVELUP video into Indian languages with Sarvam Content Studio's Dubbing API.

Each mentor keeps their own voice and their own timing. Sarvam bills every second of the video once
for each language, so the price is shown first and nothing starts without --yes.

uv run python scripts/dub_trailer.py trailer.mp4 hindi telugu --out dubbed --yes
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

import httpx
from pydantic import ValidationError
from sarvamai import SarvamAI

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from levelup.languages import LANGUAGES  # noqa: E402
from levelup.settings import get_settings  # noqa: E402

CAN_DUB = [name for name in LANGUAGES if name not in ("english", "hinglish")]
RUPEES_A_MINUTE = 40
"""Pay as you go, without the editor, on 26 December 2026. GST is extra."""
FINISHED = {"completed", "partial_failure"}
STOPPED = {"failed", "deleted"}
LONGEST_WAIT = 30 * 60


def seconds_of(video: Path) -> float:
    show = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0"]
    return float(subprocess.check_output([*show, str(video)]))


def sarvam_code(language: str) -> str:
    code = LANGUAGES[language].code
    # Dubbing calls Odia or-IN. Speech and translation call it od-IN.
    return "or-IN" if code == "od-IN" else code


def dub(video: Path, languages: list[str], out: Path) -> list[Path]:
    dubbing = SarvamAI(api_subscription_key=get_settings().sarvam_api_key, timeout=300).dubbing
    codes = {sarvam_code(language): language for language in languages}
    job = dubbing.create(
        source_language_code="en-IN",
        target_language_codes=list(codes),
        export_options=["video"],
        voice_cloning=True,
        num_speakers=-1,
        register="modern-colloquial",
        job_name=video.stem,
    ).data
    dubbing.upload(job.upload_url, video)
    print("Job", job.job_id)
    try:
        dubbing.start(job_id=job.job_id)
    except ValidationError:
        # Sarvam starts the job, but sarvamai 0.1.52 cannot read the answer. The status can be read.
        pass

    saved: dict[str, Path] = {}
    started = time.monotonic()
    while len(saved) < len(codes) and time.monotonic() - started < LONGEST_WAIT:
        time.sleep(10)
        state = dubbing.get_live_status(job_id=job.job_id).data
        print(
            f"{state.status}: {state.current_step_label or ''} {state.progress or 0}%", flush=True
        )
        if state.status in STOPPED:
            raise SystemExit(f"Sarvam stopped the job: {state.error_message}")
        if state.status not in FINISHED:
            continue
        exports = dubbing.get_export_status(job_id=job.job_id).data.exports
        for export in exports:
            language = codes.get(export.target_language)
            if export.status != "completed" or language is None or language in saved:
                continue
            saved[language] = out / f"{video.stem}-{language}.mp4"
            saved[language].write_bytes(httpx.get(export.download_url, timeout=300).content)
            print("Saved", saved[language])
        if exports and all(export.status in {"completed", "failed"} for export in exports):
            break
    return list(saved.values())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument(
        "languages",
        nargs="+",
        choices=[name for name in LANGUAGES if name not in ("english", "hinglish")],
    )
    parser.add_argument("--out", type=Path, default=Path("."))
    parser.add_argument("--yes", action="store_true", help="spend the credits")
    chosen = parser.parse_args()
    minutes = seconds_of(chosen.video) / 60
    price = minutes * RUPEES_A_MINUTE * len(chosen.languages)
    print(f"{minutes:.1f} minutes in {len(chosen.languages)} languages: about ₹{price:.0f}")
    if not chosen.yes:
        return print("Add --yes to start.")
    chosen.out.mkdir(parents=True, exist_ok=True)
    missing = len(chosen.languages) - len(dub(chosen.video, chosen.languages, chosen.out))
    if missing:
        raise SystemExit(f"{missing} of the languages did not finish.")


if __name__ == "__main__":
    main()
