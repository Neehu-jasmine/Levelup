/**
 * Draws a fighter as pixel art: flat bands of colour, a dark line round every part, no smoothing.
 * Everything is worked out from the joints of a pose, so any movement can be drawn at any moment.
 */
import type { Slug } from "@/lib/api";
import { between, type Move, type Pose } from "./poses";

export const WIDTH = 124;
export const HEIGHT = 124;
const PIXEL = 2.6; // pose units in one pixel
const FLOOR = 300;
const SIZE = { torso: 78, upperArm: 41, foreArm: 40, thigh: 60, shin: 62 };

type Point = [x: number, y: number];
/** From the line round it to the light on it. */
type Ramp = [ink: number, dark: number, middle: number, light: number];

const hex = (color: string) => {
  const n = parseInt(color.slice(1), 16);
  return (0xff000000 | ((n & 0xff) << 16) | (n & 0xff00) | (n >> 16)) >>> 0;
};
const ramp = (ink: string, dark: string, middle: string, light: string): Ramp => [hex(ink), hex(dark), hex(middle), hex(light)];
const further = ([ink, dark, middle]: Ramp): Ramp => [ink, dark, dark, middle];

type Outfit = Record<"skin" | "hair" | "top" | "sleeve" | "trim" | "legs" | "shin" | "shoe", Ramp> & { eye: number };

const OUTFITS: Record<Slug, Outfit> = {
  naruto: {
    skin: ramp("#4a2020", "#b06a45", "#dd9a68", "#f7c391"),
    hair: ramp("#120d22", "#2a2150", "#473a86", "#8577d6"),
    top: ramp("#0e1233", "#1f2c6b", "#3248a0", "#5876d8"),
    sleeve: ramp("#0e1233", "#1f2c6b", "#3248a0", "#5876d8"),
    trim: ramp("#4a0a16", "#a51f2b", "#e23a35", "#ff7a55"),
    legs: ramp("#1a1a30", "#a9adc4", "#dfe0ea", "#ffffff"),
    shin: ramp("#3b2a2a", "#b99b70", "#ead6a4", "#fff3cd"),
    shoe: ramp("#0c0b1c", "#1c1b38", "#2d2c55", "#4e4d86"),
    eye: hex("#ff8a2a"),
  },
  avengers: {
    skin: ramp("#2c1418", "#74412f", "#a76544", "#cf8a5e"),
    hair: ramp("#0b0d18", "#1a2036", "#2f3a5c", "#5a6f9e"),
    top: ramp("#111a2c", "#9fb2c6", "#e3ecf4", "#ffffff"),
    sleeve: ramp("#0c1626", "#26415f", "#3c6790", "#69a3d0"),
    trim: ramp("#4d2300", "#d9820f", "#ffb62e", "#ffe48a"),
    legs: ramp("#0a1220", "#1f3450", "#34557a", "#5a86b0"),
    shin: ramp("#111a2c", "#9fb2c6", "#e3ecf4", "#ffffff"),
    shoe: ramp("#4d2300", "#d9820f", "#ffb62e", "#ffe48a"),
    eye: hex("#3fd0ff"),
  },
  harry_potter: {
    skin: ramp("#54261f", "#c98763", "#f2bf98", "#ffe0c2"),
    hair: ramp("#3a1010", "#8c3216", "#cf5a22", "#ff9a4a"),
    top: ramp("#2e0716", "#6b1530", "#a32543", "#d9506a"),
    sleeve: ramp("#3a3040", "#b9adb6", "#f1e8dc", "#ffffff"),
    trim: ramp("#08261f", "#17604a", "#269570", "#63d6a2"),
    legs: ramp("#14141f", "#33364d", "#50556f", "#7f86a4"),
    shin: ramp("#14141f", "#33364d", "#50556f", "#7f86a4"),
    shoe: ramp("#1f0f0c", "#47241a", "#75402a", "#a9683f"),
    eye: hex("#2fae6a"),
  },
};
const WHITE = hex("#ffffff");

const reach = ([x, y]: Point, angle: number, length: number): Point => {
  const turn = (angle * Math.PI) / 180;
  return [x + Math.sin(turn) * length, y + Math.cos(turn) * length];
};

/** Works out where every joint is, then rests the lowest one on the floor. */
function joints(pose: Pose, front: boolean) {
  const across = pose.torso - 90;
  const neck = reach([0, 0], pose.torso, SIZE.torso);
  const limb = (gap: number, root: Point, [upper, lower]: [number, number], a: number, b: number): Point[] => {
    const start = reach(root, across, gap);
    const middle = reach(start, upper, a);
    return [start, middle, reach(middle, lower, b)];
  };
  // In front view limb 0 is on the left of the picture; in side view it is the far limb.
  const sides = front ? [-1, 1] : [0, 0];
  const arms = sides.map((side, i) => limb(side * 27, reach(neck, pose.torso, -13), pose.arms[i], SIZE.upperArm, SIZE.foreArm));
  const legs = sides.map((side, i) => limb(side * 12, [0, 0], pose.legs[i], SIZE.thigh * (pose.thigh ?? 1), SIZE.shin));
  const nod = front ? 180 + (pose.torso - 180) * 1.3 : pose.torso;
  const head = reach(neck, nod, 33);
  const lowest = Math.max(12, ...legs.flat().map(([, y]) => y), ...(front ? [] : arms.map((arm) => arm[2][1])), neck[1] + 6);
  return { neck, arms, legs, head, nod, drop: FLOOR - 12 - lowest };
}

class Sheet {
  readonly pixels = new Uint32Array(WIDTH * HEIGHT);
  private part = new Uint32Array(WIDTH * HEIGHT);
  private move: Point = [0, 0];

  shift(x: number, y: number) {
    this.move = [x, y];
  }

  toPixel([x, y]: Point): Point {
    return [(x + this.move[0]) / PIXEL + WIDTH / 2, (y + this.move[1]) / PIXEL];
  }

  /** Colours every pixel near `at` that `color` gives a colour for. It gets distances in pose units. */
  fill(at: Point, size: number, color: (x: number, y: number) => number | undefined) {
    const [cx, cy] = this.toPixel(at);
    const far = size / PIXEL + 1;
    for (let y = Math.max(0, Math.floor(cy - far)); y < Math.min(HEIGHT, cy + far); y++) {
      for (let x = Math.max(0, Math.floor(cx - far)); x < Math.min(WIDTH, cx + far); x++) {
        const found = color((x + 0.5 - cx) * PIXEL, (y + 0.5 - cy) * PIXEL);
        if (found) this.part[y * WIDTH + x] = found;
      }
    }
  }

  /** Puts down everything filled since the last part, with no line. */
  lay() {
    this.part.forEach((color, at) => color && (this.pixels[at] = color));
    this.part.fill(0);
  }

  /** Puts down everything filled since the last call as one part, with a line round it. */
  ink(line: number) {
    const { part, pixels } = this;
    for (let y = 0; y < HEIGHT; y++) {
      for (let x = 0; x < WIDTH; x++) {
        const at = y * WIDTH + x;
        if (part[at]) pixels[at] = part[at];
        else if ((x > 0 && part[at - 1]) || (x < WIDTH - 1 && part[at + 1]) || part[at - WIDTH] || part[at + WIDTH]) pixels[at] = line;
      }
    }
    part.fill(0);
  }
}

/** Light comes from the upper left. `side` runs from -1 to 1 across a round shape whose edge points along `edge`. */
const tone = (side: number, edge: Point) => {
  const light = side * (edge[0] * -0.55 + edge[1] * -0.83);
  return light > 0.38 ? 3 : light < -0.3 ? 1 : 2;
};

type Look = (along: number, side: number, tone: number) => number | undefined;

/** A limb from a to b, as thick at each point along it as `thick` says. */
function limb(sheet: Sheet, a: Point, b: Point, thick: (along: number) => number, colors: Ramp, look?: Look) {
  const [dx, dy] = [b[0] - a[0], b[1] - a[1]];
  const long = Math.hypot(dx, dy) || 1;
  const [ux, uy] = [dx / long, dy / long];
  sheet.fill([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], long / 2 + 24, (x, y) => {
    const run = x * ux + y * uy + long / 2;
    const along = Math.min(1, Math.max(0, run / long));
    const off = x * uy - y * ux;
    const wide = thick(along);
    if (Math.hypot(off, run - along * long) > wide) return;
    const side = off / wide;
    const shade = tone(side, [uy, -ux]);
    return look?.(along, side, shade) ?? colors[shade];
  });
}

const swell = (from: number, to: number, more: number) => (along: number) => from + (to - from) * along + Math.sin(along * Math.PI) * more;

function leg(sheet: Sheet, slug: Slug, [hip, knee, foot]: Point[], angle: number, front: boolean, outer: number, far: boolean) {
  const wear = OUTFITS[slug];
  const as = (colors: Ramp) => (far ? further(colors) : colors);
  const [cloth, shin, shoe] = [as(wear.legs), as(wear.shin), as(wear.shoe)];
  const toe: Point = front ? [foot[0] + outer * 15, foot[1] + 5] : reach(foot, angle + 80, 20);
  const heel: Point = front ? [foot[0] - outer * 3, foot[1] + 2] : reach(foot, angle + 80, -4);
  limb(sheet, heel, toe, swell(10, 7.5, 1.5), shoe, slug === "naruto" ? (along, side) => (along > 0.72 && side * (front ? outer : 1) > -2 ? wear.skin[2] : undefined) : undefined);
  sheet.ink(shoe[0]);
  if (slug === "naruto") {
    limb(sheet, knee, foot, swell(11, 7.5, 1), shin, (along) => (Math.floor(along * 11) % 2 ? shin[1] : undefined));
    sheet.ink(shin[0]);
    const cuff = reach(knee, angle, 30);
    const folds: Look = (along, side) => (Math.abs(((along * 6 + side * 0.9) % 1.5) - 0.7) < 0.16 && side > -0.35 ? cloth[1] : undefined);
    limb(sheet, hip, knee, swell(16, 17, 4), cloth, folds);
    limb(sheet, knee, cuff, swell(17, 13, 3), cloth, folds);
    sheet.ink(cloth[0]);
    return;
  }
  const folds: Look = (along, side) => (along > 0.74 && Math.abs(((along * 9 + side) % 1.4) - 0.6) < 0.18 ? cloth[1] : undefined);
  limb(sheet, hip, knee, swell(16, 12.5, 2.5), cloth, folds);
  limb(sheet, knee, foot, swell(12.5, 9, 1.5), shin === cloth ? cloth : wear.legs === wear.shin ? cloth : shin);
  sheet.ink(cloth[0]);
  if (slug === "avengers") {
    limb(sheet, reach(knee, angle, 17), foot, swell(12.5, 10, 2), shin, (along) => (along < 0.12 ? wear.trim[2] : undefined));
    sheet.ink(shin[0]);
    limb(sheet, reach(knee, angle, -3), reach(knee, angle, 4), () => 9, as(wear.trim));
    sheet.ink(wear.trim[0]);
  }
}

function arm(sheet: Sheet, slug: Slug, [shoulder, elbow, hand]: Point[], angle: number, far: boolean) {
  const wear = OUTFITS[slug];
  const as = (colors: Ramp) => (far ? further(colors) : colors);
  const [skin, sleeve, trim] = [as(wear.skin), as(wear.sleeve), as(wear.trim)];
  const fore = slug === "naruto" ? skin : sleeve;
  limb(sheet, elbow, hand, swell(9, 7, 3), fore, slug === "naruto"
    ? (along) => (along > 0.5 && along < 0.86 ? wear.shin[Math.floor(along * 20) % 2 ? 1 : 3] : undefined)
    : slug === "avengers" ? (along) => (along > 0.42 ? as(wear.top)[along > 0.5 ? 2 : 1] : undefined) : (along) => (along > 0.86 ? as(wear.top)[2] : undefined));
  sheet.ink(fore[0]);
  // The fist, with a line between the fingers.
  const glove = slug === "avengers" ? trim : skin;
  const fist = reach(hand, angle, 5);
  sheet.fill(fist, 14, (x, y) => {
    if (Math.hypot(x, y) > 11.8) return;
    const turn = (angle * Math.PI) / 180;
    const [along, across] = [x * Math.sin(turn) + y * Math.cos(turn), x * Math.cos(turn) - y * Math.sin(turn)];
    if (along > 0 && Math.abs(Math.abs(across) - 3.4) < 1.3 && along < 7) return glove[1];
    return glove[x + y < -4 ? 3 : x + y > 7 ? 1 : 2];
  });
  sheet.ink(glove[0]);
  // The sleeve widens into a round shoulder. The ninja's is torn off above the elbow.
  limb(sheet, shoulder, elbow, (along) => (along < 0.3 ? 14.5 - along * 6 : 12.7 - (along - 0.3) * 4), sleeve,
    slug === "naruto" ? (along, _, shade) => (along > 0.6 ? skin[shade] : along > 0.52 ? sleeve[1] : undefined) : undefined);
  sheet.ink(sleeve[0]);
}

/** Drawn upright from the hips, then turned with the body. */
function torso(sheet: Sheet, slug: Slug, angle: number, front: boolean) {
  const wear = OUTFITS[slug];
  const turn = (angle * Math.PI) / 180;
  const [sin, cos] = [Math.sin(turn), Math.cos(turn)];
  const local = (x: number, y: number): Point => [x * -cos + y * sin, x * sin + y * cos]; // across, up
  const neck = reach([0, 0], angle, SIZE.torso);
  limb(sheet, reach(neck, angle, -8), reach(neck, angle, 12), () => 9, further(wear.skin));
  sheet.ink(wear.skin[0]);
  sheet.fill([0, 0], 100, (x, y) => {
    const [r, u] = local(x, y);
    if (u < -10 || u > 79) return;
    const half = front
      ? u < 14 ? 19 - (u + 10) * 0.08 : u < 58 ? 17 + ((u - 14) / 44) ** 0.8 * 13 : 30 - Math.max(0, u - 64) ** 1.5 * 0.42
      : u < 14 ? 16 : u < 58 ? 15 + ((u - 14) / 44) * 4 : 19 - Math.max(0, u - 66) * 0.9;
    if (Math.abs(r) > half) return;
    const side = r / half;
    const shade = side < -0.45 || (u > 66 && side < 0.3) ? 3 : side > 0.42 ? 1 : 2;
    const top = wear.top[shade];
    const chest = front && ((Math.abs(u - 42 - Math.abs(r) * -0.12) < 1.5 && Math.abs(r) > 3 && Math.abs(r) < 21) || (Math.abs(r) < 1.4 && u > 18 && u < 62));
    if (slug === "naruto") {
      if (u > 5 && u < 18) return wear.trim[shade];
      if (u <= 5) return wear.top[1];
      if (front) {
        const cross = r + (u - 46) * 0.62; // the jacket folds over itself
        if (u > 44 && Math.abs(r) < (u - 44) * 0.36) return wear.skin[r < 0 ? 2 : 1];
        if (Math.abs(cross) < 2.2 && u < 62) return wear.shin[2];
        if (u > 30 && Math.abs(r) > (u - 44) * 0.36 && Math.abs(r) < (u - 44) * 0.36 + 4.5) return wear.shin[2];
      }
      if (Math.abs(((u + r * 0.7) % 15) - 6) < 1.3 && r > 4 && u < 44) return wear.top[1];
      return top;
    }
    if (slug === "avengers") {
      if (u < 4) return wear.legs[shade];
      if (u < 12) return wear.trim[shade];
      if (front && Math.hypot(r, u - 48) < 7) return Math.hypot(r + 1.5, u - 49.5) < 3.4 ? WHITE : OUTFITS.avengers.eye;
      if (Math.abs(u - 60 + Math.abs(r) * 0.9 - (front ? 0 : 6)) < 3) return wear.trim[2];
      if (Math.abs(r) > half - 7 && u < 50) return wear.legs[shade];
      if (chest || (u > 15 && u < 36 && Math.abs((u % 9) - 4) < 1.3 && Math.abs(r) < 11)) return wear.top[1];
      return top;
    }
    if (u < 2) return wear.legs[shade];
    if (u < 8) return wear.top[1];
    if (front && u > 36 && Math.abs(r) < (u - 36) * 0.42) return Math.abs(r) < 3 ? wear.trim[2] : wear.sleeve[r > 0 ? 1 : 2];
    if (front && u > 32 && Math.abs(r) < (u - 32) * 0.42 + 3) return hex("#ffc84a");
    if (Math.abs((u % 7) - 3) < 1.2 && Math.abs((r + 40) % 8 - 4) < 1.6) return wear.top[1]; // knitting
    return top;
  });
  sheet.ink(wear.top[0]);
}

/** A strip of cloth that waves behind the fighter. */
function ribbon(sheet: Sheet, from: Point, long: number, tilt: number, wave: number, wide: number, colors: Ramp) {
  sheet.fill(from, long + 16, (x, y) => {
    const along = -x / long;
    if (along < 0 || along > 1) return;
    const middle = tilt * along + Math.sin(along * 5 - wave) * 7 * along;
    const half = wide * (1 - along * 0.35);
    if (Math.abs(y - middle) > half) return;
    return colors[y - middle < -half * 0.3 ? 3 : y - middle > half * 0.35 ? 1 : 2];
  });
  sheet.ink(colors[0]);
}

type Spike = [ax: number, ay: number, bx: number, by: number, tipX: number, tipY: number];

// Hair is a cap and spikes, in pose units from the middle of the head, with up as positive.
const HAIR: Record<Slug, { back: Spike[]; front: Spike[]; crown: number }> = {
  naruto: {
    crown: 30,
    back: [[-26, 8, -14, 28, -45, 26], [-28, -8, -22, 14, -44, 4], [-20, 22, 0, 34, -28, 50], [-8, 28, 12, 32, -4, 60], [6, 28, 24, 22, 24, 53], [16, 26, 29, 8, 44, 34], [22, 12, 27, -8, 42, 8], [-26, -4, -16, -14, -34, -20]],
    front: [[-29, 24, -13, 26, -25, -10], [-20, 28, -2, 28, -12, 3], [-6, 28, 12, 28, 6, 5], [8, 28, 24, 24, 19, 2], [18, 26, 30, 18, 28, -8]],
  },
  avengers: {
    crown: 30,
    back: [[-27, 0, -20, 20, -32, 10], [18, 18, 28, 2, 33, 14]],
    front: [[-28, 12, -4, 30, -30, 38], [-18, 24, 10, 32, -12, 48], [0, 26, 24, 26, 12, 49], [12, 28, 30, 10, 34, 38], [-29, 20, -21, 22, -28, -4], [21, 22, 29, 18, 28, -4], [-20, 24, 18, 26, 22, 12]],
  },
  harry_potter: {
    crown: 31,
    back: [[-30, 14, -16, -4, -39, -26], [-28, -4, -12, -16, -27, -44], [30, 14, 16, -4, 38, -24], [28, -4, 12, -16, 26, -42], [-22, 18, -8, 34, -36, 34], [-10, 26, 14, 30, 8, 48], [14, 26, 28, 12, 38, 32]],
    front: [[-30, 22, -12, 28, -31, -14], [-22, 28, 2, 30, -17, 4], [-6, 30, 16, 28, 2, 8], [8, 30, 26, 26, 21, 4], [18, 28, 31, 16, 31, -14]],
  },
};

const inSpike = ([ax, ay, bx, by, cx, cy]: Spike, x: number, y: number) => {
  const cut = (px: number, py: number, qx: number, qy: number) => (qx - px) * (y - py) - (qy - py) * (x - px);
  const [p, q, r] = [cut(ax, ay, bx, by), cut(bx, by, cx, cy), cut(cx, cy, ax, ay)];
  return (p >= 0 && q >= 0 && r >= 0) || (p <= 0 && q <= 0 && r <= 0);
};

function head(sheet: Sheet, slug: Slug, at: Point, nod: number, front: boolean, blink: boolean) {
  const wear = OUTFITS[slug];
  const turn = ((180 - nod) * Math.PI) / 180;
  const [sin, cos] = [Math.sin(turn), Math.cos(turn)];
  const local = (x: number, y: number): Point => [x * cos + y * sin, x * sin - y * cos]; // across, up
  const { back, front: fringe, crown } = HAIR[slug];
  const hair = (spikes: Spike[]) => (x: number, y: number) => {
    const [r, u] = local(x, y);
    for (const [i, spike] of spikes.entries()) {
      if (!inSpike(spike, r, u)) continue;
      const lean = (r - (spike[0] + spike[2] + spike[4]) / 3) * 0.9 - (u - (spike[1] + spike[3] + spike[5]) / 3) * 0.35;
      return wear.hair[lean < -3.5 ? 3 : lean > 3 ? 1 : i % 3 === 2 ? 1 : 2];
    }
  };
  sheet.fill(at, 64, hair(back));
  sheet.fill(at, 40, (x, y) => {
    const [r, u] = local(x, y);
    if (Math.hypot(r * 1.02, u - 2) < crown && u > -12) return wear.hair[r + u * -0.6 < -16 ? 3 : r > 16 ? 1 : 2];
  });
  sheet.ink(wear.hair[0]);

  // Turned to the side, the face sits further round and shows an ear.
  const look = front ? 0 : 3;
  sheet.fill(at, 40, (x, y) => {
    const [r, u] = local(x, y);
    if (u > 22 || u < -29) return;
    const half = u > -9 ? 25 : 25 * (1 - ((-9 - u) / 20) ** 1.7 * 0.68);
    if (Math.abs(r - look) > half) return;
    const [i, j] = [Math.round(r / PIXEL - (front ? 0 : 3.4)), Math.round(u / PIXEL)];
    const eye = Math.abs(i) - 4;
    if (j === 2 && eye >= -2 && eye <= 2) return wear.hair[0]; // brows, low and cross
    if (j === 3 && eye >= 1 && eye <= 3) return wear.hair[0];
    if (blink ? j === -1 && Math.abs(eye) < 2 : j === 1 && Math.abs(eye) < 2) return wear.skin[0];
    if (!blink && j <= 0 && j >= -2 && Math.abs(eye) < 2) {
      if (eye > 0) return j === -2 ? wear.skin[2] : WHITE;
      return j === 0 ? wear.skin[0] : wear.eye;
    }
    if (i === 0 && j === -4) return wear.skin[1];
    if (j === -7 && i >= -1 && i <= 2) return wear.skin[0];
    if (slug === "harry_potter" && j === -4 && (Math.abs(i) === 4 || Math.abs(i) === 6)) return wear.skin[1]; // freckles
    if (slug === "naruto" && Math.abs(i) < 3 && j === -4) return WHITE; // a plaster over the nose
    return wear.skin[u > 9 || r - look > 15 || u < -25 ? 1 : r - look < -13 ? 3 : 2];
  });
  sheet.ink(wear.skin[0]);

  if (slug === "naruto") {
    // A cloth band across the forehead, plain, with a stitched edge.
    sheet.fill(at, 40, (x, y) => {
      const [r, u] = local(x, y);
      if (u > 8 && u < 19 && Math.abs(r) < 27) return wear.trim[r < -12 ? 3 : r > 13 ? 1 : 2];
    });
    sheet.ink(wear.trim[0]);
  }
  sheet.fill(at, 64, (x, y) => {
    const [r, u] = local(x, y);
    if (u > 20 && Math.hypot(r, u - 2) < crown) return wear.hair[r < -4 && r > -16 && u > 24 ? 3 : r > 15 ? 1 : 2];
  });
  sheet.fill(at, 64, hair(fringe));
  sheet.ink(wear.hair[0]);
  if (slug === "avengers") {
    // An earpiece, and a visor pushed up into the hair.
    for (const side of front ? [-1, 1] : [-0.35]) {
      const [ex, ey] = [side * 25.5, -1];
      sheet.fill([at[0] + ex * cos + ey * sin, at[1] + ex * sin - ey * cos], 9, (x, y) => (Math.hypot(x, y) < 4 ? wear.trim[x + y < 0 ? 3 : 2] : undefined));
      sheet.ink(wear.trim[0]);
    }
  }
}

function props(sheet: Sheet, prop: Move["prop"], front: boolean) {
  const wood = ramp("#33170f", "#7a4425", "#b16c38", "#dd9a57");
  const stone = ramp("#232646", "#5c6593", "#8a94c0", "#b7c0e2");
  if (prop === "wall") {
    sheet.fill([111, 165], 150, (x, y) => {
      if (Math.abs(x) > 13 || Math.abs(y) > 135) return;
      const row = Math.floor((y + 135) / 20);
      const line = (y + 135) % 20 < PIXEL || Math.abs(x - (row % 2 ? 5 : -5)) < PIXEL / 2;
      return stone[line ? 1 : x < -8 ? 3 : 2];
    });
    sheet.ink(stone[0]);
  }
  if (prop === "stool") {
    const middle = front ? 0 : -4;
    for (const side of [-1, 1]) {
      sheet.fill([middle + side * 24, 266], 50, (x, y) => (Math.abs(x) < 5 && Math.abs(y) < 32 ? wood[side < 0 ? 2 : 1] : undefined));
    }
    sheet.fill([middle, 228], 50, (x, y) => (Math.abs(x) < 34 && Math.abs(y) < 8 ? wood[y < -3 ? 3 : 2] : undefined));
    sheet.ink(wood[0]);
  }
}

/** One picture of a fighter. `t` is how far through the movement it is, and `clock` moves cloth and eyes, in seconds. */
export function sprite(slug: Slug, move: Move, t: number, clock: number): Uint32Array {
  const sheet = new Sheet();
  const front = move.view === "front";
  const pose = between(move, t);
  const body = joints(pose, front);
  const lying = Math.abs(pose.torso - 180) > 45;
  const wear = OUTFITS[slug];
  const shadow = hex("#141232");
  const [wide, middle] = [lying ? 128 : 78, FLOOR];
  sheet.fill([0, middle], 140, (x, y) => ((x / wide) ** 2 + (y / 11) ** 2 < 1 && (Math.round(x / PIXEL) + Math.round(y / PIXEL)) % 2 === 0 ? shadow : undefined));
  sheet.lay();
  props(sheet, move.prop, front);

  sheet.shift(lying ? (pose.torso > 180 ? 20 : -20) : 0, body.drop);
  if (slug !== "avengers" && !lying) {
    const knot = reach(body.neck, pose.torso, slug === "naruto" ? 50 : -4);
    if (slug === "naruto") {
      ribbon(sheet, [knot[0] - 20, knot[1] + 2], 52, -4, clock * 6, 4.5, wear.trim);
      ribbon(sheet, [knot[0] - 20, knot[1] + 6], 44, 18, clock * 6 + 1, 4.5, wear.trim);
    } else ribbon(sheet, [knot[0] - 12, knot[1]], 58, 14, clock * 5, 8, wear.trim);
  }
  const legs = () => body.legs.forEach((points, i) => leg(sheet, slug, points, pose.legs[i][1], front, i ? 1 : -1, !front && i === 0));
  const reachArm = (i: number) => arm(sheet, slug, body.arms[i], pose.arms[i][1], !front && i === 0);
  if (!front) reachArm(0);
  legs();
  torso(sheet, slug, pose.torso, front);
  if (slug === "harry_potter") {
    limb(sheet, reach(reach(body.neck, pose.torso, -4), pose.torso - 90, front ? -17 : -12), reach(reach(body.neck, pose.torso, -4), pose.torso - 90, front ? 17 : 12), swell(7, 7, 2), wear.trim, (along) => (Math.floor(along * 6) % 2 ? wear.sleeve[2] : undefined));
    sheet.ink(wear.trim[0]);
  }
  if (front) [0, 1].forEach(reachArm);
  head(sheet, slug, body.head, body.nod, front, clock % 3.4 < 0.14);
  if (!front) reachArm(1);
  return sheet.pixels;
}
