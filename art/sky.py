"""Backdrops without cubes: the sky, the great pale sun, the sea, mist and falling water."""

import numpy as np
from PIL import Image, ImageFilter

from studio import rgb


def noise(width, height, cells, seed, wrap=True):
    """Smooth random hills from 0 to 1. `cells` is how many fit across and down."""
    pick = np.random.default_rng(seed)
    total, weight = np.zeros((height, width), np.float32), 0
    for octave in range(5):
        across, down = cells[0] * 2**octave, cells[1] * 2**octave
        if across > width or down > height:
            break
        dots = pick.random((down + 3, across + 3)).astype(np.float32)
        if wrap:
            dots[:, across : across + 3] = dots[:, :3]
        x, y = np.linspace(0, across, width, False), np.linspace(0, down, height, False)
        i, j = x.astype(int), y.astype(int)
        u, v = x - i, (y - j)[:, None]
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        a = dots[j][:, i] * (1 - u) + dots[j][:, i + 1] * u
        b = dots[j + 1][:, i] * (1 - u) + dots[j + 1][:, i + 1] * u
        total += (a * (1 - v) + b * v) * 0.5**octave
        weight += 0.5**octave
    total /= weight
    return (total - total.min()) / (total.max() - total.min())


def ramp(places, stops):
    """Blends colours placed along 0 to 1."""
    at = [s[0] for s in stops]
    return np.stack([np.interp(places, at, [rgb(s[1])[c] for s in stops]) for c in range(3)], -1)


def finish(picture, seed=1):
    """A trace of grain, so wide gradients never show bands."""
    grain = np.random.default_rng(seed).normal(0, 1.1, picture.shape[:2])[..., None]
    return np.clip(picture + grain, 0, 255).astype(np.uint8)


def heaven(stops, width=1600, height=1100, seed=4, streaks=0.32, tint="#fff3df", stars=90):
    """A deep sky with thin high cloud and a few last stars."""
    down = np.linspace(0, 1, height)[:, None] * np.ones((1, width))
    sky = ramp(down, stops)
    wisps = np.clip(noise(width, height, (3, 14), seed) * 0.6 + noise(width, height, (6, 40), seed + 1) * 0.5 - 0.62, 0, 1) * 2.2
    wisps *= np.clip(1 - np.abs(down - 0.42) * 2.1, 0, 1) * streaks
    sky = sky * (1 - wisps[..., None]) + np.array(rgb(tint)) * wisps[..., None]
    pick = np.random.default_rng(seed)
    for _ in range(stars):
        x, y, big = pick.integers(2, width - 4), int(pick.random() ** 1.7 * height * 0.42), pick.random() < 0.25
        size = 3 if big else 2
        sky[y : y + size, x : x + size] += (255 - sky[y : y + size, x : x + size]) * pick.uniform(0.35, 0.95)
    return Image.fromarray(finish(sky))


def daystar(size=900):
    """The pale sun behind the worlds, with a wide soft halo."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) - size / 2 + 0.5
    far = np.hypot(x, y) / (size / 2)
    disc = 0.56
    light = np.clip((disc - far) * size / 5, 0, 1)
    halo = np.clip(1 - (far - disc) / (1 - disc), 0, 1) ** 2.4 * 0.62
    marks = noise(size, size, (4, 4), 9)
    body = ramp(np.clip(far / disc, 0, 1) ** 2 * 0.7 + marks * 0.3, [(0, "#fffbe6"), (0.5, "#fff3c4"), (1, "#ffe6a0")])
    glow = np.ones_like(body) * np.array(rgb("#ffeec0"))
    color = body * light[..., None] + glow * (1 - light[..., None])
    alpha = light + halo * (1 - light)
    return Image.fromarray(np.dstack([color, alpha * 255]).astype(np.uint8))


def sea(width=1600, height=420, seed=6):
    """Calm water that darkens towards us, with sparkle under the sun."""
    down = np.linspace(0, 1, height)[:, None] * np.ones((1, width))
    water = ramp(down, [(0, "#cfe6e6"), (0.06, "#9fd0dc"), (0.3, "#4d9dc4"), (0.65, "#22659c"), (1, "#123f78")])
    # Ripples widen as they come closer.
    x = np.linspace(0, 1, width)[None, :] * np.ones((height, 1))
    depth = 1 / (down + 0.06)
    field = noise(1024, 1024, (24, 64), seed)
    i = ((x - 0.5) * depth * 0.16 * 1024).astype(int) % 1024
    j = (depth * 0.62 * 1024).astype(int) % 1024
    swell = (field[j, i] - 0.5) * np.clip(down * 6, 0, 1)
    water += swell[..., None] * np.array([70, 80, 84])
    beam = np.exp(-(((x - 0.5) / (0.06 + down * 0.12)) ** 2))
    glint = np.clip((swell - 0.1) * 7, 0, 1) * beam + np.exp(-down * 16) * beam * 0.6
    water = water * (1 - glint[..., None] * 0.85) + np.array(rgb("#fff4cf")) * glint[..., None] * 0.85
    return Image.fromarray(finish(water))


def mist(width=1400, height=360, seed=11):
    """A soft bank of fog that repeats sideways."""
    thick = noise(width, height, (3, 3), seed)
    down = np.linspace(-1, 1, height)[:, None]
    alpha = np.clip(thick * 1.7 - 0.55, 0, 1) * np.clip(1 - down**2, 0, 1) ** 1.4
    color = np.ones((height, width, 3)) * np.array(rgb("#f3f6ff"))
    return Image.fromarray(np.dstack([color, alpha * 215]).astype(np.uint8))


def waterfall(width=48, height=512, seed=3):
    """Falling water in blocky strands. The strip repeats from top to bottom."""
    pick = np.random.default_rng(seed)
    strip = np.ones((height, width, 3)) * np.array(rgb("#58c4f2"), np.float32)
    tones = [np.array(rgb(c), np.float32) for c in ("#eafcff", "#b4f0ff", "#36a2e4", "#8adfff", "#2488d2")]
    for column in range(0, width, 4):
        for _ in range(9):
            start, long = pick.integers(0, height // 4) * 4, pick.integers(5, 30) * 4
            tone, soft = tones[pick.integers(len(tones))], pick.uniform(0.45, 1)
            rows = np.arange(start, start + long) % height
            strip[rows, column : column + 4] = strip[rows, column : column + 4] * (1 - soft) + tone * soft
    alpha = np.full((height, width), 242.0)
    alpha[:, :4] = alpha[:, -4:] = 170
    return Image.fromarray(np.dstack([strip, alpha]).astype(np.uint8))


def spray(size=320, seed=5):
    """The puff of mist where a waterfall lands."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size * 2 - 1
    far = np.hypot(x, y * 1.6)
    alpha = np.clip(1 - far, 0, 1) ** 1.3 * (0.55 + 0.6 * noise(size, size, (5, 5), seed))
    return Image.fromarray(np.dstack([np.full((size, size, 3), 250), np.clip(alpha, 0, 1) * 235]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))


def haze(picture, color, near, foot=0.0):
    """Air between us and something far away: a tint, thicker towards its foot."""
    body = np.asarray(picture, np.float32).copy()
    down = np.linspace(0, 1, body.shape[0])[:, None, None]
    strength = np.clip(near + foot * down**1.6, 0, 1)
    body[..., :3] = body[..., :3] * (1 - strength) + np.array(rgb(color)) * strength
    return Image.fromarray(body.astype(np.uint8))
