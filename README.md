# ⚔️ LEVELUP
### Your real life is your main quest.

**Your excuses have had their winning streak. It's time to break it.**

You said you'd start tomorrow. You said the same thing yesterday. And guess what? **Captain Goro remembers.** 👀

LEVELUP is a fitness RPG you can actually talk to. Tell your AI mentor why you're skipping today's workout in English, Hinglish or 10 Indian languages. Your mentor fires back with a personalised voice roast, challenges your excuses and gives you a short workout mission.

Complete the mission, earn your XP and make your mentor admit defeat. 🏆

**Less excuses. More quests. Real-life character development.**

### ▶️ [Play it live](https://levelup-c8r2.onrender.com) · 🎬 [Watch the trailer](https://drive.google.com/file/d/1tjyhqlL6hkGno3B3LXNqhoNXeBEVkB14/view?usp=sharing) · 📺 [See how to play](https://levelup-c8r2.onrender.com/how-to-play)

![Captain Goro roasts an excuse in Telugu, the player says "Watch me", trains and wins a badge](docs/levelup.gif)

🏆 Built for the [Sarvam Year-End Hackathon 2026](https://www.sarvam.ai/year-end-hackathon) · Track: **Hit the Gym** · A fan project, [not affiliated](#-fan-project-disclaimer) with Naruto, Avengers or Harry Potter

## 👉 Prove your mentor wrong in one minute

No sign-up and no download. Open [the game](https://levelup-c8r2.onrender.com) and tap **Roast me now**.

![A roast, thirty seconds of marching, and the mentor admitting defeat](docs/dare.webp)

### ⚔️ How to Challenge Your Mentor

1. **Make an excuse.** Say it, type it, or tap "I'll start tomorrow."
2. **Accept the challenge.** Hit "Prove it. 30 seconds" and march on the spot until the timer runs out.
3. **Claim your victory.** Hear your mentor admit defeat. You've earned that win!
4. **Test the boundaries.** Now say, "My knee hurts." Watch the jokes stop immediately. Your mentor switches from roasting to care and recovery.

**LEVELUP challenges your excuses, never your health.** 💚

Under each answer, **How Sarvam AI answered** shows what every model did and how long it took.

## 💡 Why LEVELUP?
**Most fitness apps track what you do. LEVELUP transforms how you experience doing it.**

A tracker can tell you that you skipped a workout. But it never asks why.

Because a resolution doesn't disappear from a chart. It fades when you start believing your own excuses. And that's exactly where LEVELUP steps in.

- **It remembers.** Your 2027 promises return in your own words, reminding you what you committed to and when you made that promise.

- **It challenges you.** Skip a training day, and your rival mentor calls you out. Show up and put in the work, and you earn your victory.

- **It adapts to your excuses.** Say, "I don't have time," and your workout becomes a four-minute mission. Say, "Everyone is asleep," and your mentor switches to a quiet routine.

- **It knows when to stop.** Pain, illness, exhaustion or a difficult day are never reasons for ridicule. Your mentor responds with understanding, encourages recovery and reminds you that rest is part of progress.

**Don't just track your progress. Build your character. Level up in real life.**

## 🌌 Pick your world

![Captain Goro, VANTA and Professor Peverina Quill in their worlds](docs/mentors.webp)

| 🍥 Naruto | 🛡️ Avengers | 🪄 Harry Potter |
| --- | --- | --- |
| **Captain Goro** is gruff, blunt and secretly believes in you | **VANTA** is cold, calm and always right | **Professor Quill** is high-pitched, witty and permanently exasperated |

Each world has its own voice, humour, missions, ranks and badges. You choose how hard the roasts hit, from 🙂 **Friendly
Teasing** to 😏 **Savage Best Friend**, 😈 **Ruthless Rival** and 💀 **Final Boss** (adults only). Rather have warm words? **Cheer Mode** never
teases, and **Surprise Me** reads your day.

Beyond the daily mission there is a gym plan, a voice companion for logging sets, a Recovery Lab, quests, a weekly boss, squads of
friends, steps, habits with one list for today, and a Trophy Room. [See every feature, with pictures](docs/features.md)

## 🧩 Powered by Sarvam AI

Take Sarvam away and there is no game. This is what happens every time you speak:

```mermaid
flowchart LR
    A[Saaras v4<br/>hears you] --> B{Prism<br/>roast or support?}
    B -->|excuse or win| C[Gemma 4 on Token Factory<br/>writes the roast or the cheer]
    B -->|question or doubt| D
    B -->|hurt or unwell| D[Sarvam 105B<br/>answers and supports]
    B -->|emergency| E[Fixed helpline<br/>message]
    C --> F[Prism<br/>checks the line]
    D --> F
    F --> G[Bulbul<br/>speaks as your mentor]
    E --> G
```

In our tests the mentor started speaking after **2.4 to 2.9 seconds**, the median for each language. We measured that with
generated voices, not yet with real microphones or phone networks. [All the figures](docs/technical.md#-performance-benchmarks)

Eleven Sarvam products have a real job here:

| Product | Its job | Code |
| --- | --- | --- |
| **Saaras v4** | Hears the player | [sarvam.py](backend/levelup/sarvam.py) |
| **Prism** | Chooses roast, hype, coach, support or emergency, and checks every written line | [safety.py](backend/levelup/safety.py) |
| **Sarvam 105B** | Picks the tool that looks up your record or does what you asked, writes comfort and support, and understands gym talk | [prompts.py](backend/levelup/prompts.py) |
| **Bulbul v3 and v4 Flash** | Gives each mentor a voice | [packs](backend/packs) |
| **Voice Agents** | A live call with your mentor that you can interrupt | [calls.py](backend/levelup/calls.py) |
| **Dictate** | Turns a spoken resolution into a clean promise | [promises.py](backend/levelup/promises.py) |
| **Document AI** | Reads a photo of your resolution list | [promises.py](backend/levelup/promises.py) |
| **Token Factory** (Gemma 4) | Writes the short roasts and cheers and writes your weekly promise report | [companion.py](backend/levelup/companion.py) |
| **Translate** | Puts a roast into a friend's language | [companion.py](backend/levelup/companion.py) |
| **Cowork** (Managed Agents) | Finds real runs and free places to train in your city | [scout.py](backend/levelup/scout.py) |
| **Content Studio** (Dubbing) | Dubbed our videos into Hindi and Telugu | [dub_trailer.py](backend/scripts/dub_trailer.py) |

**Languages:** English, Hinglish, हिन्दी, తెలుగు, தமிழ், ಕನ್ನಡ, മലയാളം, मराठी, বাংলা, ગુજરાતી, ਪੰਜਾਬੀ and ଓଡ଼ିଆ. Mentors
speak them, and the menus change with them.

## 🛟 Savage, but safe

![Professor Quill answers a sore knee with kindness, in Hinglish](docs/support.webp)

## 🛡️ Built to Challenge, Designed to Care

At LEVELUP, motivation should never come at the cost of someone's well-being.

- **Roast the excuse, never the person.** Body, appearance, health, disability, identity, intelligence and personal circumstances are always off-limits.

- **Rules control the experience; AI brings the personality.** Our code determines exercises, XP and whether a roast is permitted. A safety word filter and Sarvam Prism provide additional checks. Either can stop the jokes.

- **Emergencies bypass AI-generated responses.** They trigger a predefined safety message with relevant helpline information.

- **Sensitive moments stay private.** Information shared about pain, illness or emotional distress is not saved.

**A safety-first promise:** No automated safety system is perfect, and LEVELUP is not a medical service. If something hurts, stop exercising. Your health always comes before the quest.

## 📊 What is real today

| Status | What |
| --- | --- |
| ✅ **Built and live** | Everything described above. Every code change runs **1138 backend tests** and **60 browser tests**, and all passed on 28 December 2026 |
| 🧪 **Still to be proved** | Real phones, a noisy gym, a squad of real friends, and a check of the ten Indian languages by native speakers |
| 🗺️ **Not built** | Apple Health, resetting a forgotten password, and mission titles, ranks and badge names in every language |

[Every feature, one by one](docs/status.md)

## 🚀 Run it yourself

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), [Node.js](https://nodejs.org) 22,
[Docker](https://docs.docker.com/get-docker/) and a [Sarvam API key](https://dashboard.sarvam.ai).

```bash
git clone https://github.com/Neehu-jasmine/Levelup.git
cd Levelup
docker compose up -d
cp backend/.env.example backend/.env
```

Paste your key into `backend/.env`, after `SARVAM_API_KEY=`. Then build the website and start the game:

```bash
cd frontend
npm ci
npm run build
cd ../backend
uv run uvicorn levelup.main:app
```

Open http://localhost:8000. To host your own copy for free:

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Neehu-jasmine/Levelup)

Built with Next.js, FastAPI and PostgreSQL. More in the [technical guide](docs/technical.md):
[architecture](docs/technical.md#-architecture) · [folders](docs/technical.md#-project-structure) · [settings](docs/technical.md#-environment-variables) · [tests](docs/technical.md#-testing)

## 📜 Fan-project disclaimer

### Fan Project Disclaimer & Creative Credits

LEVELUP is an independent fan-inspired project and is not affiliated with, endorsed by, or sponsored by the owners of Naruto, Marvel/Avengers, or Harry Potter. All related names and trademarks belong to their respective owners.

The mentors, original writing, and artwork featured in LEVELUP were created specifically for this project. No official logos, character artwork, or copyrighted dialogue are used.

The two player avatars and four training characters are based on character sheets created by Neeha Jasmine using ChatGPT. Neeha Jasmine also provided the two developer portraits and the campfire illustration featured in the project.

We appreciate the creative effort and imagination that helped bring the LEVELUP universe to life.

<img width="1241" height="691" alt="LEVELUP poster: a player with headphones, a robot companion and the tagline Your Real Life is Your Main Quest" src="https://github.com/user-attachments/assets/5a3c70b8-aaf8-4456-ab7f-f6797a73f021" />

Created with passion by **Neeha Jasmine and Chinna Ranga** for the **Sarvam Year-End Hackathon 2026**. 🚀
