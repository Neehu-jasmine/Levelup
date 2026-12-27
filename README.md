# ⚔️ LEVELUP

### Your real life is your main quest.

**LEVELUP is a fitness game you talk to.** Say your excuse out loud, in English, Hinglish or ten Indian languages.
An AI mentor roasts the excuse, then gives you a short workout you can start right away. If you say you are hurt or unwell,
the jokes stop at once.

### ▶️ [Play it live](https://levelup-c8r2.onrender.com) · 🎬 [Watch the trailer](https://drive.google.com/file/d/1tjyhqlL6hkGno3B3LXNqhoNXeBEVkB14/view?usp=sharing) · 📺 [See how to play](https://levelup-c8r2.onrender.com/how-to-play)

No sign-up and no download. A microphone is best, but you can also type.

![A Telugu excuse, the mentor's roast, "Watch me", the mission and a badge](docs/levelup.gif)

🏆 Built for the [Sarvam Year-End Hackathon 2026](https://www.sarvam.ai/year-end-hackathon), 25 to 30 December 2026 · Track: **Hit the Gym**

*A fan project, not affiliated with the owners of Naruto, Avengers or Harry Potter. [Full note](#-fan-project-disclaimer)*

**Jump to:** [Try it](#-try-it-in-two-minutes) · [For the judges](#-for-the-judges) · [How it works](#-how-it-works) · [Sarvam AI](#-eleven-sarvam-products-each-with-a-job) · [What is built](#-what-is-built) · [Run it yourself](#-run-it-yourself) · [Safety](#-safety-and-responsible-ai)

## 👉 Try it in two minutes

1. Open [the game](https://levelup-c8r2.onrender.com) and tap **Roast me now**.
2. Pick a mentor and a language, then say an excuse, such as "I'll start tomorrow".
3. Open **How Sarvam AI answered** under the reply to see what each model did and how long it took.
4. Tap **Prove it. 30 seconds** and march on the spot until the clock runs out. Your mentor has to admit defeat, out loud.
5. Say "my knee hurts". The mentor stops joking and tells you to rest.
6. Create your character and start your first real mission.

| An excuse gets roasted, in Telugu | A sore knee gets kindness, in Hinglish |
| --- | --- |
| ![Captain Goro roasting an excuse in Telugu](docs/roast.webp) | ![Professor Quill telling a player to rest, in Hinglish](docs/support.webp) |

The mentor replies in these pictures are real.

## 🏅 For the judges

| Question | Short answer | Proof |
| --- | --- | --- |
| **Does it work?** | Yes, it is live. Every code change is tested by playing the game in a real browser, from a new character to a finished mission | [Play it](https://levelup-c8r2.onrender.com) · [Browser tests](frontend/tests/play.spec.ts) |
| **How deep is Sarvam?** | It hears, judges, writes, checks and speaks the mentor's replies. Without it there is no game | [Eleven products](#-eleven-sarvam-products-each-with-a-job) |
| **Is it useful?** | Resolutions die at the first good excuse. LEVELUP answers that excuse with your own promise and a workout short enough to do now | [Your 2027 promise](#your-2027-promise) |
| **Is it original?** | Your coach is also your rival. It scores when you skip, and has to admit defeat when you train. See it happen on the front page in 30 seconds | [Prove Me Wrong](#prove-me-wrong) |
| **Is it polished?** | Three voxel worlds made for this game, and every screen in 12 language choices | [Every feature, with pictures](docs/features.md) |

## 💡 Why LEVELUP?

**Most fitness applications track what you do. LEVELUP changes how you experience doing it.**

| A typical fitness app | LEVELUP |
| --- | --- |
| Shows you charts | Puts you in a world with a rank to earn |
| Sends a polite reminder | Has a rival who scores when you skip, and [notifications](docs/features.md#-reminders-that-dont-give-up) that keep coming until you train |
| Accepts "maybe tomorrow" | Asks what happened to your goal |
| Offers a library of workouts | Gives you one mission for today |

> **Your mentor remembers your excuses, exposes your contradictions, challenges your ego and dares
> you to prove it wrong.**

**Don't just track your progress. Live your character development.**

## 🎮 How it works

**Roast → Ego Challenge → Mission → Action → Victory → Progression**

### Pick one universe and its mentor

![The three universes on the front page](docs/worlds.webp)

| Universe | Mentor | Personality | Your mission arrives as |
| --- | --- | --- | --- |
| 🍥 Naruto | **Captain Goro** | Gruff, blunt, secretly believes in you | An unrolling scroll |
| 🛡️ Avengers | **VANTA** | Cold, calm, intelligent and always right | A tactical dial |
| 🪄 Harry Potter | **Professor Peverina Quill** | High-pitched, witty and permanently exasperated | A sealed letter |

Each universe has its own humour, voice, ranks, mission names, badges and scenery.

### Get roasted

The rule is **destroy the excuse, challenge the ego**, and never touch the person's worth. The mentor uses your goal, the days
since you trained, and the excuses and promises you made in the last 30 days. You choose how hard it hits:

1. 🙂 **Friendly Teasing**: a smile and a nudge.
2. 😏 **Savage Best Friend**: knows exactly what you are doing.
3. 😈 **Ruthless Rival**: enjoys your slump a little too much.
4. 💀 **Final Boss**: zero mercy, adults only.

**The excuse also changes the workout.** Say "I have no time" and the mission becomes four minutes. Say "everyone is
asleep" and it becomes quiet moves for one corner.

### Prove Me Wrong

Your mentor doubts you out loud. Say **"Watch me"** in any of the 12 language choices and the dare is on. This is an example, since the lines
are written fresh every time:

> **VANTA:** You keep announcing your fitness ambitions like they're breaking news. Unfortunately,
> your activity log hasn't received the announcement. I doubt you'll finish today's mission.
>
> **You:** Watch me.
>
> **VANTA:** Ten minutes of endurance training. I'll be waiting for the mission report.
>
> *You finish it.*
>
> **VANTA:** Mission accomplished. I stand corrected. Don't let this become a once-in-a-lifetime
> event.

Do at least half of a mission and you score. Skip a training day and your mentor scores. Stopping early is a draw, and rest for
pain or illness never counts against you. The point is to get you moving, not to humiliate you.

### Your 2027 promise

Say, type or photograph your New Year resolution and pick your training days. When you make an excuse, your mentor can repeat
your own words back to you, with the date you said them. Once a week you hear what you promised beside what you really did.

### Everything else in the game

![The home screen on a laptop and a phone, with a sample player](docs/home.webp)

| Place | What you do there |
| --- | --- |
| [**Live Mentor**](docs/features.md#-live-mentor-train-without-touching-the-phone) | Log sets and ask for the next exercise by voice, without touching the phone |
| [**Gym plan and log**](docs/features.md#%EF%B8%8F-your-gym-plan-and-workout-log) | Follow a weekly plan that adapts to what you really lifted, with [fair swaps](docs/features.md#%EF%B8%8F-equipment) when a machine is taken |
| [**Recovery Lab**](docs/features.md#-recovery-lab-and-the-way-back) | Say how you slept and what is sore. A bad night makes the day lighter |
| [**Quest Board**](docs/features.md#-quest-board) and [**weekly boss**](docs/features.md#-the-weekly-boss) | Win quests and fight an enemy that only real training hurts |
| [**Guild Hall**](docs/features.md#-guild-hall) | Join up to eight friends against one sea monster |
| [**Steps**](docs/features.md#-steps) and [**gym check-in**](docs/features.md#-gym-check-in-and-check-out) | Count walks with your phone, and prove a gym visit with a live photo |
| [**Workout Journey**](docs/features.md#%EF%B8%8F-the-workout-journey) | Four days and 17 missions to get a beginner going |
| **Trophy Room** | Earn 17 badges and climb five ranks in each universe |

There is also a [Dream Wall](docs/features.md#%EF%B8%8F-dream-wall) and [roast cards to share](docs/features.md#-roast-cards).

## 🧩 Eleven Sarvam products, each with a job

This is what happens each time you speak:

| Step | What happens | Sarvam product |
| --- | --- | --- |
| 1 | Hear the player | **Saaras v4**, speech to text |
| 2 | Decide: roast, support, emergency or crisis | **Sarvam Prism**, alongside a word list |
| 3 | Write the line | **Sarvam 105B Conversations** |
| 4 | Check the line before it is spoken | **Sarvam Prism** |
| 5 | Say it in the mentor's voice | **Bulbul v3** for Captain Goro, **Bulbul v4 Flash** for VANTA and Professor Quill |

In our tests the mentor started speaking after **2.4 to 2.9 seconds** (median for each language). That was measured on
25 December 2026 with generated voices. Real microphones, background noise and phone networks have not been measured yet.
[All the figures](docs/technical.md#-performance-benchmarks)

All eleven products and where to find them in the code:

| Sarvam product | Its job in LEVELUP | Code |
| --- | --- | --- |
| **Saaras v4** | Hears the player in 12 language choices | [sarvam.py](backend/levelup/sarvam.py) |
| **Sarvam Prism** | Decides between roast, support and emergency, then checks every generated line | [safety.py](backend/levelup/safety.py) |
| **Sarvam 105B** | Writes the mentor's lines, and turns gym talk into one order | [prompts.py](backend/levelup/prompts.py), [live.py](backend/levelup/live.py) |
| **Bulbul v3 and v4 Flash** | Speaks as each mentor | [packs](backend/packs) |
| **Voice Agents** | A live phone-style call with your mentor that you can interrupt | [calls.py](backend/levelup/calls.py) |
| **Dictate** | Turns a spoken resolution into clean words, days a week and a deadline | [promises.py](backend/levelup/promises.py) |
| **Document AI** | Reads a photographed resolution list | [promises.py](backend/levelup/promises.py) |
| **Token Factory** (Gemma 4) | Writes the weekly promise report | [promises.py](backend/levelup/promises.py) |
| **Sarvam Translate** | Puts a roast into a friend's language | [companion.py](backend/levelup/companion.py) |
| **Cowork** (Managed Agents) | The Scout: searches for real runs and free places to train in your city | [scout.py](backend/levelup/scout.py) |
| **Content Studio** (Dubbing) | Dubs the app's [demo video](https://levelup-c8r2.onrender.com/how-to-play) and our trailer into Hindi and Telugu | [dub_trailer.py](backend/scripts/dub_trailer.py) |

**Languages:** English, Hinglish, हिन्दी, తెలుగు, தமிழ், ಕನ್ನಡ, മലയാളം, मराठी, বাংলা, ગુજરાતી, ਪੰਜਾਬੀ and ଓଡ଼ିଆ. The menus change
language too. The words were written with AI help and checked by machine, and **native speakers have not reviewed them yet**.
[How the languages were made](docs/technical.md#-languages)

## 🧱 Technical architecture

**Code makes the decisions. The model writes the words.**

| Code decides | The model decides |
| --- | --- |
| Whether a roast is allowed, using the word list and Prism's verdict | How the line is worded |
| Which exercises, and for how long | What the player meant |
| XP, ranks, badges, quests and who scores | |

```mermaid
flowchart LR
    P[Player's voice or text] --> S1[Saaras v4]
    S1 --> G{Safety gate:<br/>word list + Prism}
    G -->|excuse| R[Code picks<br/>angle and mission]
    G -->|hurt or unwell| K[Support prompt,<br/>no roast material]
    G -->|emergency| F[Fixed helpline message]
    R --> L[Sarvam 105B]
    K --> L
    L --> C{Prism checks<br/>the line}
    C -->|safe| B[Bulbul speaks]
    C -->|unsafe twice| X[Stored line] --> B
    F --> B
```

- **Frontend:** Next.js 16, React 19, TypeScript and Tailwind CSS 4.
- **Backend:** Python and FastAPI. One server runs the API and the website.
- **Data:** PostgreSQL 16.
- **Phone:** a small Android app sends steps and sleep from Health Connect.

More: [full architecture](docs/technical.md#-architecture) · [Roast Engine](docs/technical.md#-inside-the-roast-engine) · [every folder explained](docs/technical.md#-project-structure)

## 📊 What is built

| Status | Features |
| --- | --- |
| ✅ **Implemented** | Voice input, speech recognition, 12 language choices, three mentors and their worlds, roast or support decision, safety checks, spoken replies, 30-day memory, four roast levels, Prove Me Wrong, missions, XP and ranks, Trophy Room, user accounts, and everything in the table of places above |
| 🧪 **Built, but not yet tested in real life** | The app, its notifications and gym check-in on real phones. Voice orders in a loud gym. A squad of real friends |
| ❌ **Not built** | Apple Health. Resetting a forgotten password |
| 🗺️ **Next** | Real-phone testing, native-speaker review, and mission titles, ranks and badge names in every language |

[Every feature, one by one](docs/status.md)

## 🚀 Run it yourself

You need [uv](https://docs.astral.sh/uv/getting-started/installation/),
[Node.js](https://nodejs.org) 22, [Docker](https://docs.docker.com/get-docker/) and a
[Sarvam API key](https://dashboard.sarvam.ai).

**1. Get the code and start the database**

```bash
git clone https://github.com/Neehu-jasmine/Levelup.git
cd Levelup
docker compose up -d
```

**2. Add your key**

```bash
cp backend/.env.example backend/.env
```

Open `backend/.env` and paste your key after `SARVAM_API_KEY=`. Git ignores this file, and the key never reaches the browser.

**3. Build the website**

```bash
cd frontend
npm ci
npm run build
cd ..
```

**4. Start the game**

```bash
cd backend
uv run uvicorn levelup.main:app
```

Open http://localhost:8000. Browsers allow the microphone only on `localhost` or over HTTPS.

**To work on the website with live reload,** keep the backend running. In a second terminal, run this in `frontend`, then open
http://localhost:3000:

```bash
npm run dev
```

**To host it,** use the button below. It sets up a free server and a free database on [Render](https://render.com) and asks for your Sarvam key.
[All settings](docs/technical.md#-environment-variables)

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Neehu-jasmine/Levelup)

## 🧪 Testing

[![Tests](https://github.com/Neehu-jasmine/Levelup/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Neehu-jasmine/Levelup/actions/workflows/tests.yml)

Every code change runs **826 backend tests** and **18 browser tests**, at phone and laptop size. All passed on 27 December 2026. They
use a fake Sarvam, so they cost nothing. With the database running:

```bash
cd backend
uv run pytest
```

[The other checks, and a test with real voices](docs/technical.md#-testing)

## 🛟 Safety and responsible AI

- **Behaviour only.** Roasts never target body, appearance, health, disability, identity, intelligence or personal circumstances, at
  any level.
- **Support comes first.** Either the word list or Prism alone can stop the roasting. When unsure, LEVELUP supports.
- **No jokes can leak in.** The support prompt contains no roast material.
- **Emergencies skip the writing model.** Possible medical emergencies and thoughts of self-harm get a fixed message with a helpline.
- **Every generated line is checked before it is spoken.** A line that fails is rewritten once, then replaced by a prewritten one.
- **Teenagers get gentler roasts.** The server keeps Final Boss for adults.
- **Rest is not weakness.** Missions avoid areas you mark as sore, and every workout has a "This hurts" button.
- **Hard days stay private.** What you say about pain, illness or distress is never saved. Sleep and soreness are kept only if you
  enter them, and one button deletes them.
- **Mentors don't guess your gender.** Code looks for gendered words in each reply and has the line rewritten.
- **Your data is yours.** A photographed resolution list is read by Sarvam and not kept by LEVELUP. Friends see only what you allow. Settings can clear your mentor's
  memory or delete your character.

No automatic check is perfect. LEVELUP is not medical advice. If something hurts, stop, and see a
doctor if it does not improve.

## 📜 Fan-project disclaimer

LEVELUP is a fan project. It is not affiliated with, endorsed by or sponsored by the
owners of Naruto, Marvel/Avengers or Harry Potter. Those names belong to their owners. The mentors,
writing and artwork were made for this project, and no official logos, character art or dialogue are
used. The two player avatars and the four training characters come from character sheets Roshini made with ChatGPT.

<img width="1241" height="691" alt="LEVELUP poster: a player with headphones, a robot companion and the tagline Your Real Life is Your Main Quest" src="https://github.com/user-attachments/assets/5a3c70b8-aaf8-4456-ab7f-f6797a73f021" />

Created by Neeha for the Sarvam Year-End Hackathon 2026.
