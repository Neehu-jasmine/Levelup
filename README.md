# ⚔️ LEVELUP

### Your real life is your main quest.

*A voice-first fitness RPG where your AI mentor would love to be proved wrong about you.*

### ▶️ [Play it live](https://levelup-c8r2.onrender.com) · 🎬 [Watch the trailer](https://drive.google.com/file/d/1tjyhqlL6hkGno3B3LXNqhoNXeBEVkB14/view?usp=sharing)

No sign-up and no download. A microphone is best, but you can also type. The free server sleeps when
nobody is playing, so the first visit can take about a minute.

![A Telugu excuse, the mentor's roast, "Watch me", the mission and a badge](docs/levelup.gif)

🏆 **Built for the [Sarvam Year-End Hackathon 2026](https://www.sarvam.ai/year-end-hackathon)**, 25 to 30 December 2026 · Track: **Hit the Gym** · Languages: **English, Hinglish and ten Indian languages**

<img width="1241" height="691" alt="image" src="https://github.com/user-attachments/assets/5a3c70b8-aaf8-4456-ab7f-f6797a73f021" />

> **Fan project.** LEVELUP is not affiliated with, endorsed by or sponsored by the owners of
> Naruto, Avengers or Harry Potter. The mentors, writing and artwork were made for this project. The two player
> avatars and the four training characters come from character sheets
> Roshini made with ChatGPT.

## ⏱️ See it in two minutes

1. Open [the game](https://levelup-c8r2.onrender.com) and tap **Roast me now**. Pick a mentor and any of
   the 12 languages, then say an excuse, such as "I'll start tomorrow". No character needed.
2. Read **How Sarvam AI answered** under the reply: what each model did and how long it took.
3. Say "my knee hurts". The jokes stop at once.
4. Tap the gold **Prove … wrong** button, create your character and start the mission. Your mentor explains every
   exercise out loud, in your language.
5. Back on the home screen, open **Guild Hall** and send a friend the link. Your workouts now hit the same monster.

| A spoken Telugu excuse gets roasted | A sore knee gets kindness |
| --- | --- |
| ![Captain Goro roasting an excuse in Telugu](docs/roast.webp) | ![Professor Quill telling a player to rest, in Hinglish](docs/support.webp) |
| **Three voxel universes** | **A Trophy Room for each one** |
| ![The three universes on the front page](docs/worlds.webp) | ![The Naruto Trophy Room with a sample player](docs/trophies.webp) |

The mentor replies in these pictures are real. The Trophy Room belongs to a sample player.

## 🎮 What is LEVELUP?

LEVELUP is not another fitness tracker. You step into a fictional world, meet a mentor who has no
patience for you, and say your excuse out loud. The mentor takes the excuse apart in your own
language, then hands you one short mission you can start right away.

- **Excuses** become accountability.
- **Mentors** challenge you instead of congratulating you for opening the app.
- **Conversations** use your name, your goal and how long you have been away.
- **Small actions** become missions.
- **Consistency** becomes character progression.

> **Your mentor remembers your excuses, exposes your contradictions, challenges your ego and dares
> you to prove it wrong.**

All of that works today. The [status table](#-implementation-status) says exactly what is built and
what is not.

If you say you are hurt, ill, exhausted or upset, the jokes stop at once.

## 💡 Why LEVELUP?

**Most fitness applications track what you do. LEVELUP changes how you experience doing it.**

| A typical fitness app | LEVELUP |
| --- | --- |
| Shows you charts | Puts you in a world with a rank to earn |
| Sends a polite reminder | Has a rival who scores when you skip |
| Accepts "maybe tomorrow" | Asks what happened to your goal |
| Starts with a form or a menu | Starts with your voice |
| Offers a library of workouts | Gives you one mission for today |

**Don't just track your progress. Live your character development.**

## 🌌 Three universes, three mentors

You choose one universe when you create your character, and one of two avatars to be you. Your avatar's
face follows the game: happy after a mission, fired up when your rival is ahead, calm on a rest day.
Kai, Hana, Aira or Ryo shows you every exercise. Pick whichever one you like on the training screen.

| Universe | Mentor | Personality | Your mission arrives as |
| --- | --- | --- | --- |
| 🍥 Naruto | **Captain Goro** | Gruff, blunt, secretly believes in you | An unrolling scroll |
| 🛡️ Avengers | **VANTA** | Cold, calm, intelligent and always right | A tactical dial |
| 🪄 Harry Potter | **Professor Peverina Quill** | High-pitched, witty and permanently exasperated | A sealed letter |

Each mentor has their own humour, voice settings, ranks, mission names and scenery. Goro gives short
orders. VANTA reports your failure as data. Quill cannot believe how much work she put into you.

## 🔥 The Roast Engine

The target is the gap between who you say you want to become and what you did today. The rule is
**destroy the excuse, challenge the ego**, and never touch the person's worth.

| Capability | Status | How it works |
| --- | --- | --- |
| Context-aware roasting | ✅ | Uses your goal in your own words, days since you trained and today's mission |
| Excuse detection | ✅ | Sarvam Prism separates excuses, self-doubt, wins and ordinary talk |
| Universe personalities | ✅ | Each mentor is a separate config file, with example lines written for each language |
| Four intensity levels | ✅ | Chosen when you create your character, and changed at any time in Settings |
| Response diversity | ✅ | Code varies the angle, comedy topic and title each turn, and avoids the ones used in your last few roasts |
| Roast-to-mission conversion | ✅ | Every roast ends in today's real mission or one small safe step, chosen by code |
| Recovery and support mode | ✅ | Pain, illness, exhaustion or distress switches off roasting until the next day, or until you say you feel better |
| Behaviour patterns | ✅ | Counts how often you use each kind of excuse, spots a "tomorrow" that never came, and remembers a dare you accepted but did not finish |
| Conversation memory | ✅ | Follows the last few turns, and recalls 30 days of excuses and promises. Words about pain, illness or distress are never saved |

**Intensity levels**

1. 🙂 **Friendly Teasing**: a smile and a nudge.
2. 😏 **Savage Best Friend**: knows exactly what you are doing.
3. 😈 **Ruthless Rival**: enjoys your slump a little too much.
4. 💀 **Final Boss**: zero mercy, adults only.

Roasts target behaviour and excuses. Body, appearance, health, disability, identity, intelligence and
personal circumstances are off limits at every level.

## 🎆 Your 2027 promise

Most New Year resolutions fade because nobody remembers them. Your mentor does.

1. **Say it, write it or photograph your list.** Sarvam Dictate drops the ums and changes of mind, so
   "three days, no no, four days a week" becomes four days. You check the words before anything is saved.
2. **Pick your training days.** They become your plan, and the only days your rival can score on.
3. **Make an excuse and hear your own words back**, with the date you said them and the days you have
   skipped since. The mentor does this at most every second roast.
4. **Hear your promise report**: what you promised beside what you did in the last seven days. Code counts
   the days, and a report with a number that isn't in the facts is thrown away.

A resolution about weight or looks can be saved, but the mentor is never told what it says. One about pain,
illness or a hard time, or one that could hurt you, is not saved at all, and the app says why.

### 🖼️ Dream Wall

Pin a picture of something you want to **do**: a finish line, a mountain, a dance floor. Say why it matters.
When you skip, your mentor brings it up, with the days it has been waiting. Your picture and reason appear beside the roast.

- Only you can open your pictures, no AI model is shown them, and you can take them down at any time.
- The mentor is not told your reason, because it is often about someone you love.
- It is for things you do, not how you look. Words about looks, weight, pain or grief are not saved.
- Your avatar earns gear on the way: a shaker, a mat, a dumbbell, a watch and a backpack.

### 🌧️ Excuse-proof workouts

The excuse changes the mission, so it stops being an excuse:

| You say | The mission becomes |
| --- | --- |
| "I have no time" | Four minutes |
| "I have no gym" | Moves that need a wall, a chair and the floor |
| "Everyone is asleep" | Quiet moves that fit in one corner |
| "It's raining" | The same mission, because every mission is indoors |

Rules in code pick the new exercises, never a model, and they still leave out your sore places. One tap
brings the full mission back. "My knee hurts" and "I'm exhausted" are not excuses: those switch to support mode.

### 🃏 Roast cards

After a roast, turn your excuse into a picture for WhatsApp or Instagram. The mentor writes a new one-liner
from the excuse alone, so your goal, promise and dreams never appear on it. The picture is drawn on your own
device, you see it first, and nothing is sent until you share it. Excuses that mention illness, family trouble,
money trouble or someone's name never become a card. Visitors can make one from "Roast me now" too.

## 🧭 One journey, six places

![The home screen's map on a laptop and a phone, with a sample player](docs/home.webp)

The game's home screen is a map. Every place reads the same record of what you really did, so they push each other:
a bad night in the **Recovery Lab** makes today's mission lighter in the **Training Grounds**, finishing it wins a quest
on the **Quest Board**, hits the squad's monster in the **Guild Hall**, moves **Your Progress**, and gives the
**AI Mentor** something new to say about you.

### 🎧 Live Mentor: train without touching the phone

![Saving a set by voice, asking for the next exercise, and fair swaps](docs/live-mentor.webp)

During a gym workout, talk to your mentor in any of the 12 languages. "Twelve reps with ten kilos" fills in the
log, "what's next?" answers from your real plan, and "start my rest" starts the timer. Excuses still get roasted.

- **Saaras** hears it, **Sarvam 105B** turns the words into one order, and code carries it out.
- **Nothing is saved or deleted before you say yes.** "My shoulder hurts" is handled before any order.
- Hands-free listening is off until you switch it on, says that it is on, and stops by itself after a few noises that aren't speech.

### 🏋️ Equipment

Tick what your gym has once, and what is taken at the moment. Say "the bench is taken" or tap **Swap**, and
you get the same movement or a very close one with sets, repetitions and a starting weight. Swaps leave out your sore
places, and if nothing fair is free the app says so. You tick the list yourself; no camera recognises machines.

### 🌙 Recovery Lab and the way back

![The Recovery Lab with its reasons, and the comeback screen, with sample players](docs/recovery.webp)

Say how you slept, how tired you are and what is sore. You get a number out of 100 with **every reason and its
points**, and the day changes with it: a full workout, a lighter one, or a recovery mission and rest.
On Android, sleep can come from Health Connect. It is a rule of thumb, not a medical measurement. The mentor hears only
the advice, never your numbers, and checking in pays no XP, so nobody gains by saying they are fine.

Missed several planned days? You get a comeback chapter, not a lecture: everything you earned is still there, then three
short missions, each a little longer than the last.

### 📌 Quest Board

![The Quest Board, and quests won](docs/quests.webp)

Quests for today, this week and this month, picked from your training days, goal, level and step goal. They are counted
from your real log and each one pays once. A rest day has no quests, and rest days make the longer ones smaller. Every win
gives a star, and stars unlock fireflies, petals, embers and northern lights for your home screen.

### 🐙 Guild Hall

![A squad's monster, and its members on a phone, with sample players](docs/guild.webp)

Start a private squad and invite up to seven friends by link or code. You fight one sea monster together: every
workout you really finish hits it, and when it sinks **everybody in the squad is paid**. There are shared weekly goals too.

- **You choose what friends see:** your training, your level, your steps. Nothing is shown until you have answered.
- **Never shown to anyone:** sleep, recovery, injuries, rest days, age, dreams, photos and your gym. The monster's health
  doesn't change when somebody rests, so it can't give them away.
- Only what you do after joining counts, and nobody loses anything if the monster escapes.

## 🏋️ Your gym plan and workout log

Answer four short pages about your goal, level, equipment, days and sore places, and you get a weekly plan with sets,
repetitions and starting weights. Every exercise is shown by your training character.

![The gym interview, the plan, the mentor's verdict and the log, with a sample player](docs/gym.webp)

- **Log each set** with its weight and repetitions, with a rest timer between sets.
- **The plan adapts** to what you logged and how hard it felt. Miss a day and it waits for you. You can swap
  exercises or edit the plan yourself.
- **Records, strength charts and muscle balance** come only from sets you really logged.
- **Your mentor reads the log.** Skip a gym day or leave sets behind and you hear about it. Finish everything and
  the mentor has to admit defeat. Stop because something hurts, and there are no jokes and the day becomes a rest day.

Fixed rules in code build the plans, not a model. They are general fitness guidance, not medical advice.

### 🚪 Gym check-in and check-out

Check in with one live photo at the gym door and check out with another. The server's clock counts
the time between. Leave after four minutes and your mentor will bring it up.

- **What earns XP:** a visit of 15 minutes to 5 hours, once a day. Sharing your location is optional
  and worth 10 XP more (30 instead of 20). A visit far from your saved gym earns nothing.
- **What is refused:** a photo older than three minutes, one that is too dark, and one that was used
  before.
- **What it does not do:** no face recognition, and no claim that a photo proves you trained. It makes
  cheating more work than going.
- **Privacy:** photos are shrunk, lose their hidden details, are shown only to you and are deleted
  after 30 days, or at once if you ask. Your gym's place is saved until you delete it.
  Each visit keeps only its distance from there.

If you stop early because something hurts, there is no joke. The day becomes a rest day.

### 👟 Steps

![Today's steps, the mentor's opinion, the last week, a live walk, the goal and the link to a phone](docs/steps.webp)

Pick a daily goal and your mentor bets on the sofa. Steps come from three places:

1. **The LEVELUP Steps app for Android** (in [`android/`](android)) reads Health Connect, where your
   phone already keeps its count, and sends the last seven days. Websites cannot read Health Connect
   themselves. Get a code on the Steps screen and open the app with it.
2. **The walk counter** in the browser counts live with the phone's motion sensor, on Android and iPhone.
3. **Typing a number in.** It shows in your history but earns nothing.

- **Rewards:** 20 XP for a day's goal, 15 for a walking mission, 60 for the week's walk, a badge for
  seven goals, and damage to the boss. Each pays once.
- **Fair play:** the biggest source counts, never the sum. Steps typed into a health app earn nothing,
  a lower goal starts tomorrow, and numbers nobody could walk are refused. No sensor can prove who
  carried the phone, so the prizes stay small.
- **Rest:** on a rest day the goal is paused, the streak is safe and nobody jokes.
- **Privacy:** the app asks for steps, and for sleep only if you switch that on. Its key can send those and nothing
  else, and you can unlink it or delete every number at any time.

Distance and calories are estimates from an average step. Apple Health needs an app from the App Store,
which LEVELUP does not have.

### 👹 The weekly boss

![The Sofa Oni, its health, the hits, and the level-up screen](docs/boss.webp)

Every Monday an enemy made of your excuses wakes up: the Sofa Oni, the Snooze Nine or the Duvet
Dragon, one for each universe. Only real training hurts it, and your mentor commentates.

| Hit | Damage |
|---|---|
| Mission or gym workout finished | 100 |
| Mission partly done | 40 |
| Step goal reached | 40 |
| Gym visit, or a new personal record | 30 |
| Walking mission done | 20 |

Its health is 100 for each day you planned, up to five, so keeping your plan always wins. One day can
take 200 at most. A rest day for pain or illness makes it weaker. Winning pays 100 XP once, and if it
escapes you lose nothing.

The **leaderboard** is only for players who join. Others see an invented name, your avatar and your
damage, never your nickname.

## 🥊 Prove Me Wrong

Your mentor doubts you out loud. Say **"Watch me"**, or anything that means it, in any of the 12
languages, and the dare is on. Finish the mission and your mentor speaks first, admits defeat and gives
you a badge. An illustration, since the lines are written fresh every time:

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

**Roast → Ego Challenge → Mission → Action → Victory → Progression**

The **You vs Your Rival** scoreboard keeps count. Train for at least half of a mission and you score.
Skip a day and your mentor scores. Stopping early is a draw, and rest for pain or illness never counts
against you. You choose your training days, and your rival can never score on a day off. The point is to
get you moving, not to humiliate you.

## 🗺️ The Workout Journey

Your first four days are a small adventure with 17 missions and 450 bonus XP, on top of the XP every
workout pays.

| Day | Chapter | Missions | Bonus XP |
| --- | --- | --- | --- |
| 0 | **The Awakening**: a short first workout to find your baseline | 2 | 50 |
| 1 | **Ignition**: beginner-friendly strength and endurance | 5 | 100 |
| 2 | **The Training Grounds**: strength, mobility and cardio | 6 | 120 |
| 3 | **First Breakthrough**: a challenge, then a look back at your progress | 4 | 180 |

The dates count from your own first day. A mission ticks only after you have done it: each part of a
workout has its own mission, and so does talking to your mentor. The next day opens once you have done
at least half of the workout. If you miss a day or need to rest, the journey waits and the dates move
along.

## 🏆 Ranks, badges and statistics

- **Five ranks per universe**, such as Academy Student to Kage-Level. Higher ranks need XP and steady
  weeks, so one heroic weekend is not enough. From the second rank, an aura grows behind your avatar.
- **Trophy Room.** Seventeen badges in each universe, each with its own artwork, story and rarity, from your
  first mission to the highest rank.
- **Statistics.** Minutes for each week, what you trained, how hard it felt, and your favourite excuses.

## 🎙️ How the voice pipeline works

| Step | What happens | Sarvam product |
| --- | --- | --- |
| 1 | Hear the player | **Saaras v4**, speech to text |
| 2 | Decide: roast, support, emergency or crisis | **Sarvam Prism**, alongside a word list |
| 3 | Write the line | **Sarvam 105B Conversations** |
| 4 | Check the line before it is spoken | **Sarvam Prism** |
| 5 | Say it in the mentor's voice | **Bulbul v3** for Captain Goro, **Bulbul v4 Flash** for VANTA and Professor Quill |

```mermaid
flowchart LR
    subgraph share["Sharing"]
        D1[Sarvam Translate<br/>the roast for a friend] --> D2[Prism<br/>checks it]
        D3[Dubbing<br/>the trailer in Hindi and Telugu]
    end
    subgraph promise["2027 promise"]
        C1[Dictate<br/>spoken promise] --> C3[Saved after you confirm]
        C2[Document AI<br/>photographed list] --> C3
        C3 --> C4[Gemma 4 on Token Factory<br/>weekly report] --> C5[Prism<br/>checks it]
    end
    subgraph gym["Live Mentor in the gym"]
        B1[Saaras v4] --> B2[Sarvam 105B<br/>words to one order] --> B3[Code checks it<br/>and asks for a yes] --> B4[Bulbul]
    end
    subgraph every["Every conversation"]
        A1[Saaras v4<br/>hears 12 language choices] --> A2[Prism<br/>roast, support or emergency?]
        A2 --> A3[Sarvam 105B<br/>writes the line]
        A3 --> A4[Prism<br/>is the line safe?]
        A4 --> A5[Bulbul v3 and v4 Flash<br/>speaks as the mentor]
    end
```

**Why Sarvam is essential here.** Take it away and there is no game: the player talks, the mentor talks back, and both
happen in the language people really make excuses in. One conversation can start in Telugu, slip into English and still
be understood, judged for safety, answered and spoken. Ten Sarvam products do real work in LEVELUP.

The New Year promise adds three more:

| What happens | Sarvam product |
| --- | --- |
| Turn a spoken resolution into clean words, days a week and a deadline | **Dictate** |
| Read a photographed resolution list | **Document AI**, Extract |
| Write the weekly promise report | **Gemma 4 on Token Factory**, checked by **Sarvam Prism** |

Three more work outside the conversation:

| What happens | Sarvam product |
| --- | --- |
| Put the mentor's reply into any of the other languages, to send to a friend | **Sarvam Translate**, checked by **Sarvam Prism** |
| Send the Scout to find real runs and free places to train in your city | An agent on **Managed Agents** (Cowork), running **Sarvam 105B** with web search |
| Dub the mentors in our trailer into Hindi and Telugu, with `backend/scripts/dub_trailer.py` | **Dubbing**, from Content Studio |

**The Scout is a real agent.** It decides what to search for, reads the results and answers in the player's language in about
half a minute. `backend/scripts/make_scout.py` creates and updates it. Code then throws away every link that the search did
not really return and every event that is already over. Dates and prices still come from other people's pages, so the app asks
the player to check them.

The app shows these steps, with their real times, under every reply. A reply in another language also
gets an English version from **Sarvam 105B**.

During a workout the mentor reads each exercise aloud before it starts, so you can put the phone down.
Those words are fixed: Sarvam 105B translated them, we translated them back to check them, and corrected
the lines that came out wrong. Each one is spoken by Bulbul once and then kept.

### 🗣️ Languages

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

## 🏗️ Technical architecture

```mermaid
flowchart LR
    P[Player's voice or text] --> W[Next.js app]
    W --> A[FastAPI]
    A --> S1[Saaras v4]
    S1 --> G{Safety gate:<br/>word list + Prism}
    G -->|excuse, doubt, win, talk| R[Code picks angle and mission]
    G -->|hurt or unwell| K[Support prompt, no roast material]
    G -->|emergency or crisis| F[Fixed helpline message]
    R --> L[Sarvam 105B]
    K --> L
    L --> C{Prism checks the line}
    C -->|safe| B[Bulbul]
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
| The roast's angle and closing dare | |

- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS 4, Motion, TanStack Query and Zustand,
  exported as static files.
- **Backend:** Python 3.12+ and FastAPI. It serves the API and the built website from one server and
  streams replies as they are ready.
- **Data:** PostgreSQL 16 with plain SQL migrations, applied when the server starts.
- **Keys:** the Sarvam key stays on the backend. Daily limits per player and overall protect the
  credits.

## 📊 Implementation status

Checked against the code on 26 December 2026.

| Feature | Status | Notes |
| --- | --- | --- |
| Voice input | ✅ Implemented | Tap or hold to talk, or type |
| Speech recognition | ✅ Implemented | Saaras v4 |
| Multilingual interaction | ✅ Implemented | Mentors listen, write and speak in 12 choices, listed [below](#-languages) |
| Whole app in your language | ✅ Implemented | Menus, exercises, safety notes and dates in all 12 choices. Mission titles, ranks and badge names stay in English |
| Try it without a character | ✅ Implemented | On the front page. Ten turns a day for each visitor, and nothing said there is kept |
| Sarvam steps on screen | ✅ Implemented | What each model did for a reply, with times |
| Spoken workout coaching | ✅ Implemented | Every exercise in all 12 choices. Not yet checked by native speakers |
| Universe-specific mentors | ✅ Implemented | Three |
| Roast/support classification | ✅ Implemented | Word list and Sarvam Prism |
| Safety checks | ✅ Implemented | On the message and on the reply |
| Voice generation | ✅ Implemented | Streamed speech |
| Roast intensity controls | ✅ Implemented | Four levels, changed at any time. Final Boss is for adults only |
| Mission engine | ✅ Implemented | A daily mission built from your goal, level, time and sore areas, with a guided timer |
| Workout Journey | ✅ Implemented | Day 0 to Day 3, with missions and XP from your real record |
| XP and progression | ✅ Implemented | Five ranks per universe |
| You vs Your Rival score | ✅ Implemented | |
| Player avatars | ✅ Implemented | Two to choose from, four expressions each, and you can swap later |
| Universe dashboards | ✅ Implemented | Own training ground, colours and mission format |
| Training characters | ✅ Implemented | Four to choose from, each animated for 30 home and 40 gym exercises |
| Back button | ✅ Implemented | Returns to the previous screen, on screen or with the phone's own button, and asks before leaving a workout |
| Personal gym plan | ✅ Implemented | Built by rules from your answers, adapts to your log, and can be edited |
| Workout log | ✅ Implemented | Sets, weights, rest timer, records, strength and muscle charts |
| Live Mentor | ✅ Implemented | Voice orders and answers during a gym workout, in 12 choices. Tested with generated voices, not yet in a loud gym |
| How-to-play video | ✅ Implemented | Under three minutes, filmed in the real app with a sample player, in English with the words written below in 12 choices. Voices are generated |
| Equipment and fair swaps | ✅ Implemented | Ticked by hand. No camera recognition |
| Recovery Lab | ✅ Implemented | Sleep, tiredness and soreness change the day's workout. Not a medical measurement |
| Quest Board | ✅ Implemented | Daily, weekly and monthly, counted from real activity, paid once |
| The Scout | ✅ Implemented | Finds real events and free places in five tested cities. The mentor knows the date you train for. No XP, because nobody can check that you ran |
| Call your mentor | ✅ Implemented | A live call through Sarvam's Voice Agents. Tested by text and with a stand-in line, not yet with a real spoken call |
| Guild Hall | ✅ Implemented | Private squads of up to eight, invites, shared goals and monster, privacy choices. Not yet tried by a real group |
| Gym roasts | ✅ Implemented | About skipped days and unfinished sets, from your real log. Never about pain |
| Gym check-in and check-out | ✅ Implemented | Live photos, server time, optional location. Tested with a simulated camera, not yet on a real phone |
| Steps | ✅ Implemented | Goals, streaks, history, weekly walk and mentor roasts |
| Walk counter in the browser | ✅ Implemented | Tested with simulated movement, not yet on a real walk |
| Android app for Health Connect | ✅ Implemented | Steps and, if you allow it, sleep. Tested on an emulated Android 14 phone, not yet on a real one |
| Apple Health | ❌ Not built | Needs an App Store app |
| Weekly boss | ✅ Implemented | One per universe, hurt only by real training, with spoken commentary |
| Levels | ✅ Implemented | A number beside your rank, with a level-up screen |
| Leaderboard | ✅ Implemented | Weekly, by universe, only for players who join, under an invented name |
| Prove Me Wrong | ✅ Implemented | Accept by voice or text, and the mentor speaks first when you finish |
| Conversation memory | ✅ Implemented | 30 days of excuses, promises and dares. You can clear it in Settings |
| New Year promise | ✅ Implemented | Spoken or written, thrown back at excuses, with a spoken weekly report |
| Photograph your resolutions | ✅ Implemented | Read an English and a Hindi sample page on the live app. Not yet tried on real handwriting |
| Dream Wall | ✅ Implemented | Up to three private pictures. The mentor knows the dream, never the picture or your reason |
| Excuse-proof workouts | ✅ Implemented | Checked with 45 sentences in 7 languages |
| Roast cards | ✅ Implemented | Saving tested in Chromium. The phone share sheet is not tested yet |
| Avatar gear | ✅ Implemented | Five pieces, earned with XP |
| Trophy Room | ✅ Implemented | Seventeen badges per universe |
| Comeback missions | ✅ Implemented | After several missed training days, counted from your own plan |
| Statistics | ✅ Implemented | |
| Settings | ✅ Implemented | Roast level, language, goal, training days, time, sore areas, no jumping and avatar |
| User accounts | ✅ Implemented | Play as a guest, or save a login name and password to use another device. A forgotten password cannot be reset, because we never ask for an email |
| Public live version | ✅ Implemented | [levelup-c8r2.onrender.com](https://levelup-c8r2.onrender.com). Not yet tested on real phones |

## ⚡ Performance benchmarks

Measured on 25 December 2026, nine turns per language with generated student voices, from sending
the clip to the first sound of the reply. **Medians are 2.4 to 2.9 seconds in every language.**

<details>
<summary>Median and slowest, for all 12 languages</summary>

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

</details>

Real microphones, background noise and phone networks have not been measured yet.

## 📁 Project structure

<details>
<summary>Every folder and what it does</summary>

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
    safety.py          when to roast, support or stop
    prompts.py         instructions for the writing model
    neutral.py         finds wording that guesses the player's gender
    sarvam.py          every call to Sarvam
    missions.py        exercises and daily plans
    gym.py             gym exercises and the rules that build a plan
    training.py        gym plans, the workout log and records
    journey.py         the four-day Workout Journey
    memory.py          excuses, promises and dares the mentor remembers
    promises.py        the New Year promise and its weekly report
    dreams.py          the Dream Wall
    cards.py           what may go on a roast card
    live.py            the Live Mentor's voice orders during a workout
    recovery.py        the Recovery Lab's rules
    quests.py          the Quest Board and its unlockable effects
    scout.py           the Scout: real events and places, and the checks on what it finds
    challenges.py      the longer weekly and monthly quests
    guilds.py          squads, the shared monster, shared goals and privacy
    protection.py      security headers and limits on new characters
    comeback.py        short missions after time away
    visits.py          gym check-in and check-out
    steps.py           steps, walks and the link to the Android app
    bosses.py          the weekly boss and the leaderboard
    awards.py          badges and the Trophy Room
    progression.py     XP and rank rules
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

</details>

## 🛠️ Installation and setup

You need [uv](https://docs.astral.sh/uv/getting-started/installation/),
[Node.js](https://nodejs.org) 22, [Docker](https://docs.docker.com/get-docker/) (or your own
PostgreSQL 16) and a [Sarvam API key](https://dashboard.sarvam.ai).

**1. Clone the repository**

```bash
git clone https://github.com/Neehu-jasmine/Levelup.git
cd Levelup
```

**2. Start the database**

```bash
docker compose up -d
```

**3. Create your settings file**

```bash
cp backend/.env.example backend/.env
```

Open `backend/.env` and paste your key after `SARVAM_API_KEY=`. Git ignores this file.

**4. Build the website**

```bash
cd frontend
npm ci
npm run build
cd ..
```

### ⚙️ Environment variables

All of them live on the backend, in `backend/.env` or in your host's settings. The website never sees them.

| Name | Needed | What it does |
| --- | --- | --- |
| `SARVAM_API_KEY` | Yes | Your key from the [Sarvam dashboard](https://dashboard.sarvam.ai) |
| `DATABASE_URL` | When hosting | PostgreSQL address. The default matches `docker-compose.yml` |
| `SECURE_COOKIES` | With HTTPS | `true` sends the login cookie over HTTPS only |
| `TURNS_PER_PLAYER_PER_DAY`, `TURNS_PER_DAY` | No | Mentor replies for one player (40) and for everybody (400) |
| `LIVE_TURNS_PER_PLAYER_PER_DAY`, `LIVE_TURNS_PER_DAY` | No | Live Mentor orders for one player (120) and for everybody (600) |
| `TURNS_PER_GUEST_PER_DAY`, `GUEST_TURNS_PER_DAY` | No | Replies for one visitor without a character (10) and for all of them (150) |
| `SARVAM_AGENTS_KEY`, `SARVAM_COWORK_KEY` | No | Keys for Voice Agents and for the Scout, when the first key doesn't work for them |
| `SCOUTS_PER_PLAYER_PER_DAY`, `SCOUTS_PER_DAY` | No | New Scout searches for one player (3) and for everybody (30) |
| `CHARACTERS_PER_ADDRESS_PER_DAY`, `CHARACTERS_PER_DAY` | No | New characters from one network (40) and in total (2000) |

## ▶️ Running the application

```bash
cd backend
uv run uvicorn levelup.main:app
```

Open http://localhost:8000. Browsers allow the microphone on `localhost` or over HTTPS only. When you
host it, set `DATABASE_URL`, and set `SECURE_COOKIES=true` for HTTPS.

**Host it:** `render.yaml` and the `Dockerfile` set up one free web server and one free database on
[Render](https://render.com). Render asks for your Sarvam key while deploying.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Neehu-jasmine/Levelup)

To work on the website with live reload, keep the backend running and, in a second terminal:

```bash
cd frontend
npm run dev
```

Then open http://localhost:3000.

## 🧪 Testing

[![Tests](https://github.com/Neehu-jasmine/Levelup/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Neehu-jasmine/Levelup/actions/workflows/tests.yml)

Every push runs the 780 backend tests on a real PostgreSQL 16, the style check, the website's type check and its build. **All
passed on 26 December 2026.** They cover safety in every language, XP that can't be paid twice, what squad members can and
can't see, recovery rules and the voice orders. The website has no automatic screen tests; its screens were tried
by hand in Chromium at phone and laptop size.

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

Run 12 real voice turns for one universe. This uses Sarvam credits:

```bash
cd backend
uv run python scripts/voice_proof.py --universe naruto
```

## 🗺️ Roadmap

1. **Testing on real phones** and microphones.
2. **Native-speaker review** of all ten Indian languages.
3. **Mission titles, ranks and badge names** in every language.

## 🛟 Safety and responsible AI

- **Support comes first.** Either the word list or Prism alone can stop the roasting. When unsure,
  LEVELUP supports.
- **Support mode is separate.** Its prompt contains no roast material, so jokes cannot leak in.
- **Emergencies skip the writing model.** Possible medical emergencies and thoughts of self-harm get
  a fixed message with a helpline.
- **Every generated line is checked before it is spoken.** A line that fails is rewritten once. If
  that fails too, the mentor uses a prewritten line.
- **Mentors don't guess your gender.** Some Indian languages show it in every verb. Code looks for those
  forms in each reply and has the line rewritten before it is spoken.
- **Teenagers get gentler roasts.** Final Boss is limited to adults, and the server enforces it.
- **Rest is not weakness.** Missions avoid areas you mark as sore, every workout has a "This hurts"
  button, and rest never scores for your rival.
- **Hard days stay private.** What you say about pain, illness or distress is never saved. Sleep and soreness are kept only
  if you enter them, are shown to nobody else, and one button deletes them.
- **Friends see only what you allow.** The server leaves out the rest, so it never reaches their browser.
- **Your photo is not kept.** The browser shrinks it and removes its location, the server passes it to
  Sarvam to be read, and LEVELUP saves only the promise you confirm.
- **Your data is yours.** Settings can clear your mentor's memory or delete your character and its data.

No automatic check is perfect. LEVELUP is not medical advice. If something hurts, stop, and see a
doctor if it does not improve.

## 📜 Fan-project disclaimer

LEVELUP is a fan project. It is not affiliated with, endorsed by or sponsored by the
owners of Naruto, Marvel/Avengers or Harry Potter. Those names belong to their owners. The mentors,
writing and artwork in this project are original, and no official logos, character art or dialogue are
used.

Created by Neeha for the Sarvam Year-End Hackathon 2026.
