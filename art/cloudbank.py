"""A bank of the landing page's own clouds that repeats sideways, for the places where one sky turns into the next.

    cd art && uv run --python 3.13 --with pillow --with numpy python cloudbank.py
"""

from pathlib import Path

import numpy as np
from PIL import Image

ART = Path(__file__).resolve().parent.parent / "frontend" / "public" / "art"
WIDE, HIGH = 1600, 300
# Cloud, width, left edge, lower edge, mirrored. Later ones are nearer.
BACK = [("cloud-2", 520, -80, 170, 0), ("cloud-3", 380, 360, 150, 1), ("cloud-1", 640, 640, 165, 1), ("cloud-2", 480, 1150, 158, 0)]
FRONT = [("cloud-1", 760, -260, 250, 0), ("cloud-3", 420, 330, 240, 0), ("cloud-1", 720, 620, 262, 1), ("cloud-2", 500, 1080, 246, 1)]


def main():
    bank = Image.new("RGBA", (WIDE, HIGH))
    for row, tint in ((BACK, 0.34), (FRONT, 0.0)):
        for name, wide, left, foot, mirrored in row:
            cloud = Image.open(ART / f"{name}.webp").convert("RGBA")
            cloud = cloud.resize((wide, cloud.height * wide // cloud.width), Image.LANCZOS)
            if mirrored:
                cloud = cloud.transpose(Image.FLIP_LEFT_RIGHT)
            body = np.asarray(cloud, np.float32).copy()
            body[..., :3] = body[..., :3] * (1 - tint) + np.array((168, 178, 226)) * tint
            cloud = Image.fromarray(body.astype(np.uint8))
            for turn in (-WIDE, 0, WIDE):  # what leaves on one side comes back on the other
                layer = Image.new("RGBA", bank.size)
                layer.paste(cloud, (left + turn, foot - cloud.height))
                bank = Image.alpha_composite(bank, layer)
    # The feet of the clouds dissolve, so the bank has no lower edge.
    out = np.asarray(bank, np.float32).copy()
    out[..., 3] *= np.clip((262 - np.arange(HIGH)) / 95, 0, 1)[:, None] ** 0.8
    Image.fromarray(out.astype(np.uint8)).save(ART / "cloudbank.webp", quality=78, method=6)


main()
