# LEVELUP in technical detail

Back to the [README](../README.md). What is finished and what isn't is in the [status table](status.md).

[Architecture](#-architecture) · [Sarvam products](#-where-each-sarvam-product-works) · [Roast Engine](#-inside-the-roast-engine) · [Languages](#-languages) · [Benchmarks](#-performance-benchmarks) · [Folders](#-project-structure) · [Settings](#-environment-variables) · [Tests](#-testing)

## 🧱 Architecture

```mermaid
flowchart LR
    P[Player's voice or text] --> W[Next.js app]
    W --> A[FastAPI]
    A --> S1[Saaras v4]
    S1 --> G{Safety gate:<br/>word list + Prism}
    G -->|excuse, doubt, win, talk| R[Code picks angle and mission]
    G -->|hurt or unwell| K[Support prompt, no roast material]
    G -->|emergency or crisis| F[Fixed helpline message]
    R -->|roast, hype| M[Gemma 4 on Token Factory]
    R -->|coach, doubt| L[Sarvam 105B]
    K --> L
    M --> C
    L --> C{Prism checks the line}
    M & L -.->|starts speaking early| B[Bulbul]
    C -->|safe, so it plays| B
    C -->|unsafe twice| X[Stored line] --> B
    F --> B
    B --> W
    A <--> D[(PostgreSQL)]
    H[Android app<br/>Health Connect] -->|steps and sleep| A
```

| Code decides | The model decides |
| --- | --- |
| Whether a roast is allowed | How the line is worded |
| Which exercises, for how long | |
| XP, ranks, badges, quests, squads and who scores | |
| How recovered you are and what that changes | |
| What is written to the workout log | What the player meant |
| What the mentor is reminded of | |
| The roast's angle, its length and how the voice sounds | |

- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS 4, Motion, TanStack Query and Zustand,
  exported as static files.
- **Backend:** Python 3.12+ and FastAPI. It serves the API and the built website from one server and
  streams replies as they are ready.
- **Data:** PostgreSQL 16 with plain SQL migrations, applied when the server starts.
- **Keys:** the Sarvam key stays on the backend. Daily limits per player and overall protect the
  credits.

## 🧩 Where each Sarvam product works

```mermaid
flowchart LR
    subgraph share["Sharing"]
        D1[Sarvam Translate<br/>the roast for a friend] --> D2[Prism<br/>checks it]
        D3[Dubbing<br/>demo video and trailer<br/>in Hindi and Telugu]
    end
    subgraph promise["2027 promise"]
        C1[Dictate<br/>spoken promise] --> C3[Saved after you confirm]
        C2[Document AI<br/>photographed list] --> C3
        C3 --> C4[Gemma 4 on Token Factory<br/>weekly report] --> C5[Prism<br/>checks it]
    end
    subgraph gym["Live Mentor in the gym"]
        B1[Saaras v4] --> B2[Sarvam 105B<br/>words to one order] --> B3[Code checks it, saves a clear set<br/>and asks a yes for the rest] --> B4[Bulbul]
    end
    subgraph every["Every conversation"]
        A1[Saaras v4<br/>hears 12 language choices] --> A2[Prism<br/>roast, support or emergency?]
        A1 --> A6[Sarvam 105B<br/>picks a tool, or none] --> A7[Code looks it up<br/>or does it] --> A3
        A2 --> A3[Gemma 4 or Sarvam 105B<br/>writes the line]
        A3 --> A4[Prism<br/>is the line safe?]
        A4 --> A5[Bulbul v3 and v4 Flash<br/>speaks as the mentor]
    end
```

**The Scout is a real agent.** It decides what to search for, reads the results and answers in the player's language in about
half a minute. `backend/scripts/make_scout.py` creates and updates it. Code then throws away every link that the search did
not really return and every event that is already over. Dates and prices still come from other people's pages, so the app asks
the player to check them.

The app shows these steps, with their real times, under every reply. A reply in another language also
gets an English version from **Sarvam 105B**.

During a workout the mentor reads each exercise aloud before it starts, so you can put the phone down.
Those words are fixed: Sarvam 105B translated them, we translated them back to check them, and corrected
the lines that came out wrong. Each one is spoken by Bulbul once and then kept.

## 🔥 Inside the Roast Engine

| Capability | Status | How it works |
| --- | --- | --- |
| Context-aware roasting | ✅ | Uses your goal in your own words, days since you trained and today's mission |
| Excuse detection | ✅ | Sarvam Prism separates excuses, self-doubt, wins and ordinary talk |
| Universe personalities | ✅ | Each mentor is a separate config file, with example lines written for each language |
| Four intensity levels | ✅ | Chosen when you create your character, and changed at any time in Settings |
| Response diversity | ✅ | Code varies the angle, comedy topic and title each turn, and avoids the ones used in your last few roasts |
| Four ways of talking | ✅ | Prism's scores pick roast, hype, coach or support. Each has its own length, model and voice settings (pace, pitch, loudness and temperature, the only ones Bulbul has) |
| Short answers | ✅ | Roasts are asked for in 5 to 16 words, depending on the level. How to do an exercise is only spoken when you ask |
| The best of four roasts | ✅ | Gemma 4 writes four roasts in one go. Prism scores how funny each one is and how hard it hits, then checks the winner for safety. If it fails, the next best is tried |
| Early voice | ✅ | Bulbul starts on a line while Prism is still checking it. The app gets the sound only if the line is safe |
| Roast-to-mission conversion | ✅ | Every roast comes with a button to today's real mission, or to one small safe step |
| Recovery and support mode | ✅ | Pain, illness, exhaustion or distress switches off roasting. Being a little tired after work gets a light tease, and only when Prism is sure. Support lasts until the next day, or until you say you feel better |
| Behaviour patterns | ✅ | Counts how often you use each kind of excuse, spots a "tomorrow" that never came, and remembers a dare you accepted but did not finish |
| Conversation memory | ✅ | Follows the last few turns, and recalls 30 days of excuses and promises. Words about pain, illness or distress are never saved |

## 🗣 Languages

English, Hinglish, हिन्दी, తెలుగు, தமிழ், ಕನ್ನಡ, മലയാളം, मराठी, বাংলা, ગુજરાતી, ਪੰਜਾਬੀ and ଓଡ଼ିଆ.

Each language is one file in `backend/languages/`: how to transcribe it, how to write it, the words
that must stop a roast, and the helpline messages. Danger words from every language are checked on
every message, because people switch languages mid-sentence.

The lines, danger words and helpline messages were written with AI help and checked by machine:
excuses must be roasted, and pain, illness, emergencies and distress must never be. **Native speakers
have not reviewed them yet.** If something sounds wrong in your language, please open an issue.

**The screens change language too.** Pick one on the front page, while creating your character or in
Settings, and every menu, exercise and safety note follows. The word lists are in
`frontend/public/text/`. Gemma 4 on Sarvam's Token Factory drafted them. We then had Sarvam 105B
translate them back into English to find wrong meanings, and corrected those by hand. That caught
real problems, such as the word "hurt" missing from a safety rule. A line without a translation
appears in English. Names such as mission titles, ranks, badges and mentors stay in English.

Hinglish captions also use Sarvam's transliteration, so you hear natural Hinglish and read it in
English letters.

## ⚡ Performance benchmarks

Measured on 25 December 2026, nine turns per language with generated student voices, from sending
the clip to the first sound of the reply. **Medians are 2.4 to 2.9 seconds in every language.**

| Language | Median | Slowest |
| --- | --- | --- |
| English | 2.5 s | 3.2 s |
| Hindi | 2.4 s | 3.9 s |
| Telugu | 2.5 s | 2.7 s |
| Hinglish | 2.4 s | 3.0 s |
| Tamil | 2.9 s | 3.0 s |
| Kannada | 2.5 s | 2.8 s |
| Malayalam | 2.6 s | 3.3 s |
| Marathi | 2.5 s | 3.6 s |
| Bengali | 2.4 s | 3.5 s |
| Gujarati | 2.5 s | 3.5 s |
| Punjabi | 2.5 s | 3.2 s |
| Odia | 2.5 s | 3.5 s |

On 27 December 2026 we sent the same twelve typed messages, in English, Hinglish and Telugu, to the version before
the four ways of talking and to the new one, at the same time. This is the median time from the text to the first sound:

| | Before | New |
| --- | --- | --- |
| First sound of the voice | 2.3 s | 1.6 s |
| Length of the spoken reply | 7.1 s | 3.1 s |

Picking the best of four roasts, added later that day, makes a roast start about a second later.

The same evening we sent the same 24 generated voice clips, in English, Hindi, Telugu and Hinglish, to the version before the mentor
could look things up and to the new one. This is the median time from sending the clip to the first sound:

| | Before | With tools |
| --- | --- | --- |
| Excuses | 2.7 s | 2.9 s |
| Questions about your record | 2.0 s | 2.1 s |
| Orders, such as marking a habit | 2.0 s | 2.2 s |
| All 24 | 2.1 s | 2.2 s |

It is not faster. What changed is the answer: before, the mentor could not look anything up, and said 0 XP to a player with 25.
Picking the tool takes about 0.45 s and runs at the same time as Prism's safety check.

Real microphones, background noise and phone networks have not been measured yet.

## 📁 Project structure

```
backend/
  packs/               one file per universe: names, ranks, mentor, voices, example lines
  languages/           one file per language: danger words, helpline messages, writing rules
  coach.yaml           what the mentor says during a workout, in every language
  live.yaml            the Live Mentor's fixed spoken lines, in every language
  migrations/          database tables
  levelup/
    main.py            HTTP routes
    companion.py       one turn of conversation
    tools.py           what the mentor may look up and do for a player
    patterns.py        missed workouts and skipped habits, and the offers they lead to
    safety.py          when to roast, support or stop
    prompts.py         instructions for the writing model
    neutral.py         finds wording that guesses the player's gender
    sarvam.py          every call to Sarvam
    missions.py        exercises and daily plans
    fit.py             harder or easier missions, from how hard the last one felt
    gym.py             gym exercises and the rules that build a plan
    training.py        gym plans, the workout log and records
    journey.py         the four-day Workout Journey
    memory.py          excuses, promises and dares the mentor remembers
    promises.py        the New Year promise and its weekly report
    dreams.py          the Dream Wall
    cards.py           what may go on a roast card
    live.py            the Live Mentor's voice orders during a workout
    handsfree.py       the same for a daily mission
    recovery.py        the Recovery Lab's rules
    habits.py          habits: plans, ticks, what the app counts by itself, and XP
    quests.py          the Quest Board and its unlockable effects
    reminders.py       notifications: when they come, what they say, how they are sent
    scout.py           the Scout: real events and places, and the checks on what it finds
    challenges.py      the longer weekly and monthly quests
    guilds.py          squads, the shared monster, shared goals and privacy
    protection.py      security headers and limits on new characters
    comeback.py        short missions after time away
    visits.py          gym check-in and check-out
    steps.py           steps, walks and the link to the Android app
    bosses.py          the weekly boss and the leaderboard
    awards.py          badges and the Trophy Room
    achievements.py    the collectible cards: streaks, counts and what they pay
    progression.py     XP and rank rules
    planned.py         which days were training days, also before a change
    stats.py           the numbers on the Stats page
    coach.py           the spoken workout instructions
    guests.py          turns for visitors without a character
    accounts.py        logins and sessions
    players.py         players, missions and the rival score in the database
  scripts/             voice timing check, landing-page samples, workout and app translations
  tests/
frontend/
  app/                 landing, character creation, sign-in and play pages
  components/          home, journey, training, mentor, quest, squad, recovery, trophy, stats and settings screens
  figure/              the four training characters and their 30 exercise movements
  worlds/              mission card for each universe
  lib/                 API client, voice, workout clock
android/               the LEVELUP Steps app, built and tested by GitHub Actions
art/                   the voxel worlds, training grounds and badges, modelled in Python and rendered with Blender.
                       heads.py cuts the training characters' heads out of their sheet
docker-compose.yml     local PostgreSQL
Dockerfile             the website and backend in one image
render.yaml            free hosting setup
```

Mentors, ranks and mission names live in `backend/packs/`. The names on the landing page live in
`frontend/lib/worlds.ts`.

## 🔁 Working on the website

`npm run build` makes the website that the backend serves. For live reload, keep the backend running and, in a second terminal:

```bash
cd frontend
npm run dev
```

Then open http://localhost:3000. Browsers allow the microphone only on `localhost` or over HTTPS.

## 🔧 Environment variables

All of them live on the backend, in `backend/.env` or in your host's settings. The website never sees them.

| Name | Needed | What it does |
| --- | --- | --- |
| `SARVAM_API_KEY` | Yes | Your key from the [Sarvam dashboard](https://dashboard.sarvam.ai) |
| `DATABASE_URL` | When hosting | PostgreSQL address. The default matches `docker-compose.yml` |
| `SECURE_COOKIES` | With HTTPS | `true` sends the login cookie over HTTPS only |
| `TURNS_PER_PLAYER_PER_DAY`, `TURNS_PER_DAY` | No | Mentor replies for one player (40) and for everybody (400) |
| `LIVE_TURNS_PER_PLAYER_PER_DAY`, `LIVE_TURNS_PER_DAY` | No | Spoken orders at the gym and in missions, for one player (120) and for everybody (600) |
| `TURNS_PER_GUEST_PER_DAY`, `GUEST_TURNS_PER_DAY` | No | Replies for one visitor without a character (10) and for all of them (150) |
| `SARVAM_AGENTS_KEY`, `SARVAM_COWORK_KEY` | No | Keys for Voice Agents and for the Scout, when the first key doesn't work for them |
| `CALLS_PER_PLAYER_PER_DAY`, `CALLS_PER_DAY` | No | Live calls for one player (2) and for everybody (12) |
| `SARVAM_AGENTS_ORG`, `SARVAM_AGENTS_SPACE`, `SARVAM_AGENTS_APP`, `SARVAM_SCOUT` | No | Which Voice Agents mentor and which Scout to use. The defaults belong to this project's Sarvam account, so set your own to use live calls or the Scout |
| `FEEDBACK_KEY` | No | Opens `/inbox`, where the maker reads the feedback players write and adds the photos under “Meet the developers”. At least 16 characters; without one the inbox stays shut. Render makes it up by itself |
| `KEEP_AWAKE` | No | On Render the app visits itself so the free server doesn't sleep. It uses about 744 of the 750 free hours a month, so turn it off (`false`) if you run a second free service |
| `SCOUTS_PER_PLAYER_PER_DAY`, `SCOUTS_PER_DAY` | No | New Scout searches for one player (3) and for everybody (30) |
| `CHARACTERS_PER_ADDRESS_PER_DAY`, `CHARACTERS_PER_DAY` | No | New characters from one network (40) and in total (2000) |

## 🧪 Testing

[![Tests](https://github.com/Neehu-jasmine/Levelup/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Neehu-jasmine/Levelup/actions/workflows/tests.yml)

Every code change runs the 1059 backend tests on a real PostgreSQL 16, the style check, the website's type check and its build. **All
passed on 27 December 2026.** They cover safety in every language, XP that can't be paid twice, what squad members can and
can't see, recovery rules and the voice orders.

Fifty-eight browser tests then play the built game in Chromium at phone and laptop size: a new player makes a promise and finishes a
mission, an excuse gets a roast, a visitor finishes the 30-second dare, chest pain brings up 112, the mentor answers a call, a call
that never connects says so, a habit is added, ticked, changed and removed, Cheer Mode ends the roasts, a card is unlocked, saved and shared, and a tired day shortens the mission.

Backend tests are free and use a fake Sarvam. The database must be running.

```bash
cd backend
uv run pytest
```

Check the backend's style:

```bash
cd backend
uv run ruff check .
```

Check the frontend's types:

```bash
cd frontend
npm run check
```

Play the game in a browser. This starts its own server with a fake Sarvam, so build the website first:

```bash
cd frontend
npx playwright install chromium
npm test
```

Run 12 real voice turns for one universe. This uses Sarvam credits:

```bash
cd backend
uv run python scripts/voice_proof.py --universe naruto
```
