/** The parts of the video at /how-to-play and what its narrator says, with the second each one starts.
 *  Made together with the video, so change both or neither. */
export const GUIDE: { at: number; label: string; lines: { at: number; text: string }[] }[] = [
  {
    at: 0,
    label: "Make your character",
    lines: [
      { at: 0.4, text: "Welcome to LEVELUP. Tap Create your character and pick one of three worlds." },
      { at: 8.2, text: "Then answer four short pages: who you are, how hard the roasts hit, what you want, and anything to go easy on." },
    ],
  },
  {
    at: 19.9,
    label: "Find your way around",
    lines: [
      { at: 20.2, text: "This is your home screen. The six tiles open every part of the game." },
      { at: 25.9, text: "Below them is the score against your mentor. Train and the point is yours. Skip a training day and your mentor gets it." },
    ],
  },
  {
    at: 33.3,
    label: "Talk to your mentor",
    lines: [
      { at: 33.5, text: "Open AI Mentor and tap the green button. Say your excuse, then tap again to send it." },
      { at: 57.7, text: "If you say that something hurts, the jokes stop and today becomes a rest day." },
    ],
  },
  {
    at: 64.2,
    label: "Do today’s mission",
    lines: [
      { at: 64.4, text: "Open Train and tap Start. The timer runs, and your mentor explains every move out loud." },
      { at: 78.1, text: "Pause or skip whenever you need to. If something hurts, tap This hurts." },
      { at: 84.0, text: "At the end, say how hard it was, and your XP comes in." },
    ],
  },
  {
    at: 89.6,
    label: "Train at the gym",
    lines: [
      { at: 89.8, text: "Going to a gym? Answer four pages and you get a weekly plan of your own." },
      { at: 99.1, text: "During the workout, tell your mentor what you lifted. Check the numbers and tap Save it." },
      { at: 116.1, text: "If a machine is taken, tap Swap and pick another move." },
    ],
  },
  {
    at: 121.8,
    label: "Check your recovery",
    lines: [
      { at: 122.0, text: "In the Recovery Lab, say how you slept, how tired you are and what is sore. When you need it, today gets lighter." },
    ],
  },
  {
    at: 132.3,
    label: "Win quests and beat the boss",
    lines: [
      { at: 132.5, text: "The Quest Board has goals for today, this week and this month." },
      { at: 138.7, text: "Every workout you finish also hits the weekly boss." },
    ],
  },
  {
    at: 143.8,
    label: "Bring your friends",
    lines: [
      { at: 144.0, text: "In the Guild Hall, start a squad, choose what friends may see, and tap Invite a friend." },
    ],
  },
  {
    at: 153.2,
    label: "Keep your progress",
    lines: [
      { at: 153.4, text: "Last, open Settings and add a login name and password. Now you can play from any phone." },
      { at: 161.9, text: "That’s it. Your first mission is waiting." },
    ],
  },
];
