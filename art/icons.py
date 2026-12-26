"""The app's icon and the mentors' faces for notifications, made from pictures that already exist.

python art/icons.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

PUBLIC = Path(__file__).resolve().parent.parent / "frontend" / "public"
MENTORS = {
    "naruto": ("goro", "#3a1c20"),
    "avengers": ("vanta", "#0e2740"),
    "harry_potter": ("quill", "#2a1d49"),
}
BARS = ((7, 15), (13.5, 10), (20, 5))
"""The left and top of the three steps in app/icon.svg, on a board of 32."""


def steps(size: int, bars: str, ground: str | None, inset: float = 0) -> Image.Image:
    big = size * 4
    board = Image.new("RGBA", (big, big), ground or (0, 0, 0, 0))
    scale = big * (1 - 2 * inset) / 32
    draw = ImageDraw.Draw(board)
    for left, top in BARS:
        corners = (left, top, left + 5, 25)
        draw.rectangle([big * inset + corner * scale for corner in corners], fill=bars)
    return board.resize((size, size), Image.LANCZOS)


def face(name: str, ground: str) -> Image.Image:
    art = Image.open(PUBLIC / "art" / f"{name}.webp").convert("RGBA")
    side = min(art.size) if name != "vanta" else max(art.size)
    left = (art.width - side) // 2
    head = art.crop((left, 0, left + side, side))
    board = Image.new("RGBA", head.size, ground)
    board.alpha_composite(head)
    return board.resize((256, 256), Image.LANCZOS).convert("RGB")


if __name__ == "__main__":
    folder = PUBLIC / "icons"
    folder.mkdir(exist_ok=True)
    for size in (192, 512):
        steps(size, "#e4713a", "#1d1a26", inset=0.1).save(folder / f"app-{size}.png")
    # Android colours this one itself, so only its shape counts.
    steps(96, "#ffffff", None).save(folder / "badge.png")
    for universe, (name, ground) in MENTORS.items():
        face(name, ground).save(folder / f"{universe}.png")
