"""Writes the workout music: three original instrumental loops, one per universe.

Every note and every sound is made here from plain arithmetic. No samples, recordings or existing
melodies are used, so the music belongs to this project.

uv run --with numpy --with scipy python art/music.py
"""

import subprocess
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

RATE = 44_100
OUT = Path(__file__).resolve().parent.parent / "frontend" / "public" / "music"
BARS = 32
LEAD_IN = 0.5  # Seconds of the loop's end before it and of its start after it, for a seamless repeat.
rng = np.random.default_rng(7)


def hz(note: float) -> float:
    return 440 * 2 ** ((note - 69) / 12)


def saw(frequency, n):
    return 2 * ((np.arange(n) * frequency / RATE + rng.random()) % 1) - 1


def sine(frequency, n):
    return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(frequency, n)) / RATE)


def cut(sound, low=None, high=None):
    if low:
        sound = sosfilt(butter(2, low, "highpass", fs=RATE, output="sos"), sound)
    if high:
        sound = sosfilt(butter(2, high, "lowpass", fs=RATE, output="sos"), sound)
    return sound


def fade(n, attack=0.004, length=0.2):
    t = np.arange(n) / RATE
    end = np.minimum(1, (n - np.arange(n)) / (0.005 * RATE))
    return np.minimum(1, t / attack) * np.exp(-t / length) * end


# Drums


def kick(deep=48, length=0.16):
    n = int(0.4 * RATE)
    t = np.arange(n) / RATE
    body = sine(deep + 130 * np.exp(-t / 0.022), n) * fade(n, 0.001, length)
    return np.tanh(2.2 * body) + 0.25 * cut(rng.normal(size=n), 2500) * fade(n, 0.0005, 0.004)


def snare(bright=1.0):
    n = int(0.3 * RATE)
    noise = cut(rng.normal(size=n), 1400, 9000) * fade(n, 0.001, 0.07)
    return 0.55 * bright * noise + 0.6 * sine(190, n) * fade(n, 0.001, 0.05)


def clap():
    n = int(0.3 * RATE)
    noise = cut(rng.normal(size=n), 900, 6500)
    hits = np.zeros(n)
    for late in (0, 0.011, 0.023):
        at = int(late * RATE)
        hits[at:] += fade(n - at, 0.001, 0.05)
    return 0.45 * noise * hits


def hat(length=0.025):
    n = int(0.15 * RATE)
    return 0.32 * cut(rng.normal(size=n), 7500) * fade(n, 0.0005, length)


def taiko(deep=62):
    n = int(0.9 * RATE)
    t = np.arange(n) / RATE
    body = sine(deep * (1 + 0.5 * np.exp(-t / 0.03)), n) * fade(n, 0.002, 0.22)
    skin = cut(rng.normal(size=n), 150, 900) * fade(n, 0.001, 0.05)
    return np.tanh(1.8 * body + 0.5 * skin)


# Instruments


def string_pluck(note, seconds):
    """A plucked string: a burst of noise that a delay line rounds off, like a shamisen."""
    n, period = int(seconds * RATE), int(RATE / hz(note))
    out = np.empty(n + period)
    out[:period] = cut(rng.uniform(-1, 1, period), None, 7000)
    for start in range(period, n + period, period):
        before = out[start - period : start]
        wave = 0.497 * (before + np.roll(before, 1))
        out[start : start + period] = wave[: len(out) - start]
    return 1.5 * out[:n] * fade(n, 0.001, 0.35)


def lead(note, seconds, bright=3200):
    n = int(seconds * RATE)
    wide = sum(saw(hz(note + off), n) for off in (-0.08, 0, 0.09)) / 3
    return cut(wide, None, bright) * fade(n, 0.006, seconds * 0.7)


def bass(note, seconds, bright=700):
    n = int(seconds * RATE)
    dirt = cut(saw(hz(note), n), None, bright) + 0.8 * sine(hz(note), n)
    return np.tanh(1.5 * dirt) * fade(n, 0.004, seconds * 0.8)


def bell(note, seconds):
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    ring = 1.6 * np.exp(-t / 0.18) * np.sin(2 * np.pi * hz(note) * 3.01 * t)
    return np.sin(2 * np.pi * hz(note) * t + ring) * fade(n, 0.002, 0.5)


def pad(notes, seconds, bright=1500):
    n = int(seconds * RATE)
    many = sum(saw(hz(note + off), n) for note in notes for off in (-0.1, 0.07)) / len(notes)
    swell = np.minimum(1, np.arange(n) / (0.12 * RATE)) * np.minimum(1, np.arange(n)[::-1] / (0.1 * RATE))
    return cut(many, 180, bright) * swell


def bow(notes, seconds, bright=2600):
    """Short, hard string strokes."""
    n = int(seconds * RATE)
    many = sum(saw(hz(note + off), n) for note in notes for off in (-0.06, 0.06)) / len(notes)
    return cut(many, 220, bright) * fade(n, 0.012, 0.11)


class Loop:
    """A stereo loop. What rings past the end comes back at the start."""

    def __init__(self, beats_per_minute):
        self.beat = 60 / beats_per_minute
        self.length = round(BARS * 4 * self.beat * RATE)
        self.parts = {name: np.zeros((self.length, 2)) for name in ("dry", "wet", "ducked")}
        self.kicks = []

    def add(self, sound, bar, beat, volume, side=0.0, to="dry"):
        at = round((bar * 4 + beat) * self.beat * RATE)
        where = np.arange(at, at + len(sound)) % self.length
        both = np.array([np.sqrt((1 - side) / 2), np.sqrt((1 + side) / 2)]) * 1.4142
        self.parts[to][where] += volume * sound[:, None] * both

    def kick(self, sound, bar, beat, volume):
        self.add(sound, bar, beat, volume)
        self.kicks.append(round((bar * 4 + beat) * self.beat * RATE))

    def mix(self, room=1.6, wet=0.16):
        # Everything soft gives way for a moment when the drum hits. That is what makes it pump.
        shape = 1 - 0.65 * np.exp(-np.arange(int(0.4 * RATE)) / (0.09 * RATE))
        give = np.ones(self.length)
        for at in self.kicks:
            where = np.arange(at, at + len(shape)) % self.length
            give[where] = np.minimum(give[where], shape)
        soft = self.parts["ducked"] * give[:, None]
        sent = self.parts["wet"] + 0.5 * soft
        n = int(room * RATE)
        tail = rng.normal(size=(n, 2)) * np.exp(-np.arange(n) / (room * RATE / 5))[:, None]
        tail = np.stack([cut(tail[:, i], 250, 5000) for i in (0, 1)], 1)
        tail /= np.sqrt((tail**2).sum(0))
        round_trip = np.concatenate([sent, sent, sent[:1]])
        echo = np.stack([fftconvolve(round_trip[:, i], tail[:, i])[self.length : 2 * self.length] for i in (0, 1)], 1)
        out = self.parts["dry"] + self.parts["wet"] + soft + wet * 4 * echo
        # Made for a phone's little speaker: less of the deepest notes, which it can't play, and more air.
        for i in (0, 1):
            side = np.concatenate([out[-RATE:, i], out[:, i]])
            side = side - 0.45 * cut(side, None, 110) + 0.9 * cut(side, 1300)
            out[:, i] = side[RATE:]
        out /= np.percentile(np.abs(out), 99.5)
        out = np.tanh(1.15 * out)
        return 0.89 * out / np.abs(out).max()


def section(bar):
    """Eight bars of build, sixteen at full force, four to breathe, four to climb back."""
    return "build" if bar < 8 else "full" if bar < 24 else "breathe" if bar < 28 else "climb"


def scrolls():
    """Ninja training: big drums and a plucked string, D with a flat second and sixth."""
    loop = Loop(144)
    drums = {"low": taiko(58), "high": taiko(98), "kick": kick(46), "clap": clap(), "hat": hat()}
    roots = [38, 38, 34, 36]
    phrase_a = [(0, 74), (0.75, 75), (1.5, 74), (2, 70), (2.5, 69), (3.25, 67)]
    phrase_b = [(0, 69), (0.5, 70), (1, 74), (1.75, 79), (2.5, 77), (3, 75), (3.5, 74)]
    phrase_c = [(0, 81), (0.75, 79), (1.5, 75), (2, 74), (3, 70), (3.5, 69)]
    phrase_d = [(0, 67), (0.75, 69), (1.5, 70), (2.25, 69), (3, 62)]
    for bar in range(BARS):
        now, root = section(bar), roots[bar // 2 % 4]
        full = now == "full"
        for beat, volume in ((0, 1), (0.75, 0.55), (1.5, 0.8), (2.5, 0.9), (3.25, 0.5)):
            loop.add(drums["low"], bar, beat, 0.62 * volume * (0.7 if now == "breathe" else 1), -0.1)
        for beat in (1, 3) if bar % 2 else (1, 2.75, 3, 3.5):
            loop.add(drums["high"], bar, beat, 0.34, 0.35)
        if now != "breathe":
            for beat in range(4):
                loop.kick(drums["kick"], bar, beat, 0.7 if full else 0.55)
            for step in range(8):
                loop.add(drums["hat"], bar, step / 2 + 0.25, 0.3 + 0.12 * (step % 2), 0.25)
        if full:
            for beat in (1, 3):
                loop.add(drums["clap"], bar, beat, 0.75)
        if now == "climb":
            for step in range(8 if bar < BARS - 1 else 16):
                every = 0.5 if bar < BARS - 1 else 0.25
                loop.add(drums["high"], bar, step * every, 0.12 + 0.03 * step * every * (bar - 26), 0.2)
        for step in range(8):
            if step not in (0, 3, 6) or full:
                note = root + (12 if step in (3, 6) else 0)
                loop.add(bass(note, 0.45 * loop.beat), bar, step / 2, 0.30, to="ducked")
        phrase = (phrase_a, phrase_b, phrase_a, phrase_d, phrase_c, phrase_b, phrase_c, phrase_d)[bar % 8]
        if now != "climb":
            for beat, note in phrase:
                loop.add(string_pluck(note, 0.9), bar, beat, 0.5, -0.25, to="wet")
                if full and bar >= 16:
                    loop.add(lead(note - 12, 0.4, 2400), bar, beat, 0.2, 0.3, to="wet")
        if bar % 2 == 0:
            loop.add(pad([root + 12, root + 19, root + 24], 8 * loop.beat, 1100), bar, 0, 0.17, to="ducked")
    return loop


def circuits():
    """Mission control: four on the floor, a running bass and wide chords in A minor."""
    loop = Loop(130)
    drums = {"kick": kick(50, 0.14), "clap": clap(), "snare": snare(), "hat": hat(), "open": hat(0.09)}
    chords = [(45, (69, 72, 76)), (41, (69, 72, 77)), (48, (67, 72, 76)), (43, (67, 71, 74))]
    tune = [
        [(0, 76), (1.5, 74), (2, 72), (3, 74)], [(0, 72), (1.5, 69), (2.5, 72), (3.5, 74)],
        [(0, 76), (1.5, 79), (2, 76), (3, 74)], [(0, 74), (1, 71), (2, 74), (3, 79)],
        [(0, 81), (1.5, 79), (2, 76), (3, 74)], [(0, 77), (1.5, 76), (2.5, 72), (3.5, 74)],
        [(0, 76), (0.75, 79), (1.5, 84), (3, 83)], [(0, 79), (1.5, 74), (2, 71), (3, 74)],
    ]
    for bar in range(BARS):
        now, (root, chord) = section(bar), chords[bar % 4]
        full = now == "full"
        if now != "breathe":
            for beat in range(4):
                loop.kick(drums["kick"], bar, beat, 0.85)
                loop.add(drums["open"], bar, beat + 0.5, 0.42, 0.15)
        for step in range(16):
            if step % 4 != 2:
                loop.add(drums["hat"], bar, step / 4, 0.2 + 0.1 * (step % 4 == 0), -0.2)
        for beat in (1, 3) if now in ("build", "full") else ():
            loop.add(drums["clap"], bar, beat, 0.8)
            loop.add(drums["snare"], bar, beat, 0.4)
        if now == "climb":
            count = (4, 8, 8, 16)[bar - 28]
            for step in range(count):
                loop.add(drums["snare"], bar, step * 4 / count, 0.25 + 0.35 * step / count)
        for step in range(16):
            if step % 4:
                note = root - 12 + (12 if step % 4 == 2 else 0)
                bright = 450 + (500 if full else 150) + 12 * (step % 8)
                loop.add(bass(note, 0.24 * loop.beat, bright), bar, step / 4, 0.36, to="ducked")
        loop.add(pad(chord, 4 * loop.beat, 2600 if full else 1300), bar, 0, 0.27, to="ducked")
        arp = [chord[0], chord[1], chord[2], chord[1] + 12, chord[2], chord[1]]
        for step in range(16):
            volume = 0.13 if full else 0.17
            loop.add(lead(arp[step % 6] + 12, 0.16, 3800), bar, step / 4, volume, 0.5 * (-1) ** step, to="wet")
        if full or now == "breathe":
            for beat, note in tune[bar % 8]:
                loop.add(lead(note, 1.1 * loop.beat, 3000), bar, beat, 0.33, to="wet")
    return loop


def moonlight():
    """The castle at night: bells over driving strings, E minor with a raised seventh."""
    loop = Loop(138)
    drums = {"low": taiko(55), "kick": kick(47), "snare": snare(0.9), "hat": hat()}
    chords = [
        (40, (64, 67, 71)), (40, (64, 67, 71)), (36, (64, 67, 72)), (38, (66, 69, 74)),
        (45, (64, 69, 72)), (40, (64, 67, 71)), (42, (66, 69, 72)), (35, (63, 66, 71)),
    ]
    tune = [
        [(0, 88), (1, 83), (1.5, 86), (2, 84), (3, 83)], [(0, 79), (1.5, 83), (2.5, 81), (3, 79)],
        [(0, 84), (1, 79), (2, 76), (2.5, 79), (3, 84)], [(0, 86), (1.5, 81), (2, 78), (3, 81)],
        [(0, 84), (0.5, 88), (1.5, 81), (2.5, 84), (3, 86)], [(0, 83), (1, 79), (2, 76), (3, 71)],
        [(0, 78), (1, 81), (2, 84), (3, 81)], [(0, 83), (1, 87), (2, 90), (3, 87)],
    ]
    gallop = (0, 0.5, 0.75, 1, 1.5, 1.75, 2, 2.5, 2.75, 3, 3.25, 3.5, 3.75)
    for bar in range(BARS):
        now, (root, chord) = section(bar), chords[bar % 8]
        full = now == "full"
        for beat, volume in ((0, 1), (1.5, 0.6), (2, 0.8), (3.5, 0.5)):
            loop.add(drums["low"], bar, beat, 0.6 * volume, -0.1)
        if now != "breathe":
            for beat in range(4):
                loop.kick(drums["kick"], bar, beat, 0.72)
            for step in range(8):
                loop.add(drums["hat"], bar, step / 2 + 0.25, 0.26, 0.2)
        if full:
            for beat in (1, 3):
                loop.add(drums["snare"], bar, beat, 0.7)
        if now == "climb":
            count = (4, 4, 8, 16)[bar - 28]
            for step in range(count):
                loop.add(drums["snare"], bar, step * 4 / count, 0.2 + 0.35 * step / count)
        for beat in gallop:
            loop.add(bow([note - 12 for note in chord], 0.24), bar, beat, 0.34 if beat % 1 else 0.46, -0.3, to="wet")
        for step in range(8):
            loop.add(bass(root, 0.42 * loop.beat, 520), bar, step / 2, 0.3, to="ducked")
        loop.add(pad([note for note in chord], 4 * loop.beat, 1700 if full else 1000), bar, 0, 0.2, to="ducked")
        if now != "climb":
            for beat, note in tune[bar % 8]:
                loop.add(bell(note - 12, 1.4), bar, beat, 0.34, 0.3, to="wet")
                if full and bar >= 16:
                    loop.add(lead(note - 12, 0.7 * loop.beat, 2300), bar, beat, 0.17, -0.2, to="wet")
        else:
            for step in range(8):
                loop.add(bell(chord[step % 3] + 12 * (step // 3 % 2), 0.8), bar, step / 2, 0.24, 0.3, to="wet")
    return loop


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, song in (("naruto", scrolls), ("avengers", circuits), ("harry_potter", moonlight)):
        loop = song().mix()
        extra = round(LEAD_IN * RATE)
        whole = np.concatenate([loop[-extra:], loop, loop[:extra]])
        sound = (whole * 32767).astype("<i2").tobytes()
        form = ["-f", "s16le", "-ar", str(RATE), "-ac", "2", "-i", "-"]
        path = OUT / f"{name}.mp3"
        command = ["ffmpeg", "-y", "-loglevel", "error", *form, "-b:a", "128k", "-map_metadata", "-1", str(path)]
        subprocess.run(command, input=sound, check=True)
        print(f"{path.name}: {len(loop) / RATE:.6f} s, {path.stat().st_size // 1024} KB")
