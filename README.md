# LEVELUP

**Your real life is your main quest.**

LEVELUP is a voice-first fitness RPG. Make an excuse out loud, in English, Hindi, Telugu or
Hinglish, and your mentor roasts the excuse and gives you one small thing to do right now. Say you
are hurt or ill, and the jokes stop.

Built for the [Sarvam Year-End Hackathon](https://www.sarvam.ai/year-end-hackathon),
25 to 30 December 2026.

> **Fan project.** LEVELUP is not affiliated with, endorsed by or sponsored by the owners of
> Naruto, Avengers or Harry Potter. The mentors, writing and artwork are original.

## What works today

Day 1 is the voice loop. Hold a button, speak, and hear a mentor answer.

| Universe | Mentor | Manner |
| --- | --- | --- |
| Naruto | Captain Goro | Gruff, blunt, secretly believes in you |
| Avengers | VANTA | Cold, calm, always right |
| Harry Potter | Professor Peverina Quill | High-pitched and permanently exasperated |

Accounts, missions, XP, ranks and the three universe dashboards are not built yet.

## How a turn works

| Step | Sarvam product |
| --- | --- |
| 1. Hear the student | Saaras v4 speech to text |
| 2. Decide: roast, support, emergency or crisis | A word list and Sarvam Prism |
| 3. Write the line | Sarvam 105B Conversations |
| 4. Check the line before it is spoken | Sarvam Prism |
| 5. Say it in the mentor's voice | Bulbul v3 and v4 Flash |

Code decides whether a roast is allowed and which small action is safe to ask for. The model only
writes the words. If any check fails, the mentor uses a kind or harmless stored line instead.
Medical emergencies and thoughts of self-harm always get a fixed message with a helpline and never
reach the writing model.

## Run it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and a
[Sarvam API key](https://dashboard.sarvam.ai).

```bash
cd backend
cp .env.example .env        # then paste your key after SARVAM_API_KEY=
uv sync
uv run uvicorn levelup.main:app --reload
```

Open http://localhost:8000, choose a universe and language, and hold the button to talk. Browsers
allow the microphone on `localhost` or over HTTPS only.

## Test it

```bash
cd backend
uv run pytest               # free and offline
uv run ruff check .
uv run python scripts/voice_proof.py --universe naruto   # 12 real turns, uses Sarvam credits
```

Measured on 25 December 2026, nine turns per language with generated student voices, from sending
the clip to the first sound of the reply:

| Language | Median | Slowest |
| --- | --- | --- |
| English | 2.5 s | 3.2 s |
| Hindi | 2.4 s | 3.9 s |
| Telugu | 2.5 s | 2.7 s |
| Hinglish | 2.4 s | 3.0 s |

Real microphones, background noise and phone networks have not been measured yet.

## Where things are

```
backend/
  packs/               one file per universe: names, mentor, voices, example lines
  levelup/
    main.py            HTTP routes
    companion.py       one turn of conversation
    safety.py          when to roast, support or stop
    prompts.py         instructions for the writing model
    sarvam.py          every call to Sarvam
    static/index.html  the voice test page
  scripts/voice_proof.py
  tests/
```

Franchise names appear only in `packs/`, so they can be renamed without touching the code.
