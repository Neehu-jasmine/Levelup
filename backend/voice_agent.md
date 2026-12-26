# The mentor who takes live calls

The call button on the Mentor screen talks to an agent on Sarvam's Voice Agents, called
**LEVELUP Mentor Call**. Its settings live at Sarvam. This is a copy of what it was told, made on
26 December 2026. Change the agent there first, then this file.

- Voice: Shubh, AI Companion (Sarvam TTS v4), pace 1.1. One voice for all three mentors.
- Languages: English, Hindi, Telugu, Tamil, Kannada, Malayalam, Marathi, Bengali, Gujarati, Punjabi, Odia
- Longest call: 180 seconds. It hangs up after two unanswered questions, 8 and 12 seconds apart.
- The app sends `player_name`, `mentor_name`, `mentor_style`, `goal`, `today` and `roast_style`
  (`levelup/calls.py`), and the opening line (`frontend/lib/call.ts`).

## Rules

