/**
 * Draws a training buddy as pixel art. The heads come from Roshini's character sheet (heads.json, cut
 * out by art/heads.py). The bodies are worked out from the joints of a pose, in the clothes on the
 * sheet, so every buddy can do every exercise.
 */
import sheetHeads from "./heads.json";
import { between, type Move, type Pose } from "./poses";

export type Buddy = keyof typeof sheetHeads;
export const BUDDIES = Object.keys(sheetHeads) as Buddy[];
export const WIDTH = 150;
export const HEIGHT = 150;
const PIXEL = 2.6; // pose units in one pixel
const FLOOR = 374;
const BENCH = 74; // how high it is
const BAR = 108; // the pull-up bar, from the top of the picture
const SIZE = { torso: 78, upperArm: 41, foreArm: 40, thigh: 58, shin: 58 };

type Point = [x: number, y: number];
/** From the line round it to the light on it. */
type Ramp = [ink: number, dark: number, middle: number, light: number];

const hex = (color: string) => {
  const n = parseInt(color.slice(1), 16);
  return (0xff000000 | ((n & 0xff) << 16) | (n & 0xff00) | (n >> 16)) >>> 0;
};
const INK = hex("#0d0d18");
const PAPER = hex("#f7f7f5");
const ramp = (dark: string, middle: string, light: string): Ramp => [INK, hex(dark), hex(middle), hex(light)];
const further = ([ink, dark, middle]: Ramp): Ramp => [ink, dark, dark, middle];

const SKIN = ramp("#d08a62", "#f6b384", "#ffc99c");
const WHITE = ramp("#b9b9c6", "#f1ece6", "#fffdf8");
const NAVY = ramp("#1d1f2e", "#2c2e41", "#3b3e55");
const LIME = ramp("#6fae35", "#a5e04b", "#c8f36f");

type Outfit = {
  jacket: Ramp;
  shirt: Ramp;
  /** Bare skin between a short top and the waistband. */
  cropped?: boolean;
  sleeve: "short" | "long";
  hand: Ramp;
  wristband?: boolean;
  /** Left and right leg of the trousers, as we see them. */
  legs: [Ramp, Ramp];
  trousers: "shorts" | "joggers";
  kneeBand?: boolean;
  shoe: Ramp;
  toe: Ramp;
};

const OUTFITS: Record<Buddy, Outfit> = {
  kai: { jacket: WHITE, shirt: NAVY, sleeve: "short", hand: SKIN, wristband: true, legs: [NAVY, WHITE], trousers: "shorts", kneeBand: true, shoe: NAVY, toe: WHITE },
  hana: { jacket: WHITE, shirt: NAVY, cropped: true, sleeve: "short", hand: NAVY, legs: [WHITE, WHITE], trousers: "joggers", shoe: NAVY, toe: LIME },
  aira: { jacket: NAVY, shirt: LIME, sleeve: "long", hand: SKIN, legs: [NAVY, NAVY], trousers: "joggers", shoe: WHITE, toe: WHITE },
  ryo: { jacket: WHITE, shirt: NAVY, sleeve: "short", hand: SKIN, legs: [NAVY, NAVY], trousers: "shorts", shoe: WHITE, toe: WHITE },
};

const LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
/** Each buddy's eyes on their picture: left and right edge of both, then top and bottom. */
const EYES: Record<Buddy, [number, number, number, number, number, number]> = {
  kai: [43, 48, 54, 59, 31, 35],
  hana: [44, 49, 57, 62, 31, 36],
  aira: [30, 36, 45, 48, 24, 29],
  ryo: [26, 28, 37, 39, 27, 30],
};
const HEADS = Object.fromEntries(
  Object.entries(sheetHeads).map(([name, { colors, neck, rows }]) => {
    const paint = colors.map(hex);
    return [name, { neck, wide: rows[0].length, cells: rows.map((row) => [...row].map((letter) => (letter === " " ? 0 : paint[LETTERS.indexOf(letter)]))) }];
  }),
) as Record<Buddy, { neck: number[]; wide: number; cells: number[][] }>;

/** How high the chin is above the floor when the back of the head rests on the pillow. */
const LIFT: Record<Buddy, number> = { kai: 40, hana: 48, aira: 42, ryo: 42 };

const reach = ([x, y]: Point, angle: number, length: number): Point => {
  const turn = (angle * Math.PI) / 180;
  return [x + Math.sin(turn) * length, y + Math.cos(turn) * length];
};

/** Works out where every joint is, then rests the lowest one on the floor. */
function joints(pose: Pose, front: boolean, prop: Move["prop"]) {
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
  const legs = sides.map((side, i) => limb(side * 14, [0, 0], pose.legs[i], SIZE.thigh * (pose.thigh ?? 1), SIZE.shin));
  // Face down, they look ahead. On their back, the head rests on a pillow.
  const lean = pose.torso - 180;
  const nod = 180 + (front ? lean * 1.2 : lean < -30 ? -28 : lean > 45 ? 42 : lean * 0.8);
  const lowest = Math.max(12, ...legs.flat().map(([, y]) => y), ...(front ? [] : arms.map((arm) => arm[2][1])), neck[1] + 6);
  const drop = prop === "rig" ? BAR - arms[0][2][1] : prop === "bench" ? FLOOR - BENCH - 20 : FLOOR - 12 - lowest - (pose.rise ?? 0);
  return { neck, arms, legs, nod, drop };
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
  ink(line = INK) {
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

  /** The white line round a whole character, like the ones on the sheet. */
  sticker(color: number) {
    const drawn = this.pixels.slice();
    for (let y = 0; y < HEIGHT; y++) {
      for (let x = 0; x < WIDTH; x++) {
        const at = y * WIDTH + x;
        if (!drawn[at] && ((x > 0 && drawn[at - 1]) || (x < WIDTH - 1 && drawn[at + 1]) || drawn[at - WIDTH] || drawn[at + WIDTH])) this.pixels[at] = color;
      }
    }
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


function leg(sheet: Sheet, buddy: Buddy, [hip, knee, foot]: Point[], angle: number, front: boolean, i: number) {
  const wear = OUTFITS[buddy];
  const far = !front && i === 0;
  const outer = i ? 1 : -1;
  const as = (colors: Ramp) => (far ? further(colors) : colors);
  const [cloth, skin, shoe, toe] = [as(wear.legs[i]), as(SKIN), as(wear.shoe), as(wear.toe)];
  const long = wear.trousers === "joggers";
  const tip: Point = front ? [foot[0] + outer * 13, foot[1] + 5] : reach(foot, angle + 80, 21);
  const heel: Point = front ? [foot[0] - outer * 4, foot[1] + 3] : reach(foot, angle + 80, -5);

  if (!long) {
    limb(sheet, knee, foot, swell(11.5, 9, 1.5), skin);
    sheet.ink();
    if (wear.kneeBand) {
      limb(sheet, reach(knee, angle, -2), reach(knee, angle, 9), () => 13, as(NAVY));
      sheet.ink();
    }
  }
  limb(sheet, reach(foot, angle, -8), reach(foot, angle, 1), () => 11.5, shoe, (along) => (along > 0.35 && along < 0.75 ? LIME[far ? 1 : 2] : undefined));
  limb(sheet, heel, tip, swell(11, 9, 2), shoe, (along, side, shade) => (along > 0.62 ? toe[shade] : side * (front ? outer : 1) < -0.55 ? as(WHITE)[2] : undefined));
  sheet.ink();
  // Lime dashes down the outer side, as on the sheet.
  const dashes: Look = (along, side) => (!far && (front ? side * outer > 0.35 : Math.abs(side) < 0.3) && along > 0.25 && along < 0.85 && Math.floor(along * 9) % 2 ? LIME[2] : undefined);
  if (long) {
    const cuff = reach(knee, angle, 39);
    const folds: Look = (along, side) => (along > 0.55 && Math.abs(((along * 7 + side) % 1.6) - 0.7) < 0.17 ? cloth[1] : undefined);
    limb(sheet, reach(knee, angle, 30), reach(knee, angle, 43), () => 11, as(NAVY));
    sheet.ink();
    limb(sheet, hip, knee, swell(17, 17.5, 3), cloth, dashes);
    limb(sheet, knee, reach(knee, angle, 28), swell(17.5, 15.5, 4), cloth, folds);
    limb(sheet, reach(knee, angle, 28), reach(cuff, angle, -5), () => 11.5, cloth);
  } else {
    limb(sheet, hip, reach(hip, Math.atan2(knee[0] - hip[0], knee[1] - hip[1]) * (180 / Math.PI), Math.hypot(knee[0] - hip[0], knee[1] - hip[1]) * 0.86), swell(17, 18, 2), cloth, dashes);
  }
  sheet.ink();
}

function arm(sheet: Sheet, buddy: Buddy, [shoulder, elbow, hand]: Point[], angle: number, far: boolean) {
  const wear = OUTFITS[buddy];
  const as = (colors: Ramp) => (far ? further(colors) : colors);
  const [skin, sleeve, glove] = [as(SKIN), as(wear.jacket), as(wear.hand)];
  const long = wear.sleeve === "long";
  limb(sheet, elbow, hand, swell(10, 8.5, long ? 3.5 : 2), long ? sleeve : skin, (along, side, shade) => {
    if (long) return along > 0.86 ? NAVY[1] : Math.abs(side) < 0.32 ? LIME[far ? 1 : 2] : undefined;
    return wear.wristband && along > 0.62 ? as(NAVY)[shade] : undefined;
  });
  sheet.ink();
  // The fist, with a line between the fingers.
  const fist = reach(hand, angle, 5);
  sheet.fill(fist, 15, (x, y) => {
    if (Math.hypot(x, y) > 12.4) return;
    const turn = (angle * Math.PI) / 180;
    const [along, across] = [x * Math.sin(turn) + y * Math.cos(turn), x * Math.cos(turn) - y * Math.sin(turn)];
    if (along > 0 && Math.abs(Math.abs(across) - 3.4) < 1.3 && along < 7) return glove[1];
    return glove[x + y < -4 ? 3 : x + y > 7 ? 1 : 2];
  });
  sheet.ink();
  if (long) {
    limb(sheet, shoulder, elbow, swell(15, 13, 1), sleeve, (_, side) => (Math.abs(side) < 0.32 ? LIME[far ? 1 : 2] : undefined));
  } else {
    limb(sheet, reach(shoulder, 0, 0), elbow, swell(11, 10, 0), skin);
    sheet.ink();
    const hem: Point = [shoulder[0] + (elbow[0] - shoulder[0]) * 0.72, shoulder[1] + (elbow[1] - shoulder[1]) * 0.72];
    limb(sheet, shoulder, hem, swell(14.5, 15.5, 1), sleeve, (along, side, shade) => (along > 0.8 ? as(NAVY)[shade] : along > 0.3 && along < 0.65 && side > 0.25 && side < 0.7 ? LIME[far ? 1 : 2] : undefined));
  }
  sheet.ink();
}

/** Drawn upright from the hips, then turned with the body. */
function torso(sheet: Sheet, buddy: Buddy, angle: number, front: boolean) {
  const wear = OUTFITS[buddy];
  const turn = (angle * Math.PI) / 180;
  const [sin, cos] = [Math.sin(turn), Math.cos(turn)];
  const local = (x: number, y: number): Point => [x * -cos + y * sin, x * sin + y * cos]; // across, up
  const neck = reach([0, 0], angle, SIZE.torso);
  limb(sheet, reach(neck, angle, -8), reach(neck, angle, 10), () => 10, further(SKIN));
  sheet.ink();
  const hem = wear.cropped ? 40 : 6; // where the jacket ends
  sheet.fill([0, 0], 100, (x, y) => {
    const [r, u] = local(x, y);
    if (u < -12 || u > 79) return;
    const loose = u > hem ? 3 : 0;
    const half = (front
      ? u < 14 ? 21 : u < 58 ? 21 + ((u - 14) / 44) ** 0.8 * 8 : 29 - Math.max(0, u - 64) ** 1.5 * 0.4
      : u < 14 ? 18 : u < 58 ? 17 + ((u - 14) / 44) * 3 : 20 - Math.max(0, u - 66) * 0.9) + loose;
    if (Math.abs(r) > half) return;
    const side = r / half;
    const shade = side < -0.45 ? 3 : side > 0.5 ? 1 : 2;
    const cloth = wear.legs[r < 0 ? 0 : 1];
    if (u < 4) return front && Math.abs(r) < 1.4 ? INK : cloth[shade];
    // The jacket hangs open: from the front we see the shirt in the middle, from the side at the chest.
    const open = front ? 11 + Math.max(0, 50 - u) * 0.1 : half;
    const inside = front ? Math.abs(r + 1) < open : r > half * 0.5;
    const seam = front ? Math.abs(Math.abs(r + 1) - open) < 1.5 : Math.abs(r - half * 0.5) < 1.5;
    if (u > hem && seam) return INK;
    if (u > hem && !inside) {
      if (u < hem + 2.6) return INK;
      const rim = front ? Math.abs(Math.abs(r + 1) - open - 3.5) < 1.6 : Math.abs(r - half * 0.5 + 3.5) < 1.6;
      if (rim && (buddy === "aira" || u > 48)) return LIME[2];
      if (!wear.cropped && Math.abs(r + 21 - (u - 16) * 0.7) < 1.8 && u > 13 && u < 24) return LIME[2];
      return wear.jacket[shade];
    }
    if (u < 9) return wear.cropped ? cloth[shade] : INK;
    if (wear.cropped && u < 22) return SKIN[shade];
    if (wear.cropped && u < 24.6) return INK;
    if (u > 66 && Math.abs(r + 1) < (u - 60) * 0.5) return SKIN[2];
    if (front && buddy === "kai" && Math.abs(u - 50 - Math.abs(r + 1) * 0.75) < 2.2 && Math.abs(r) < 9) return LIME[2];
    if (wear.cropped && u > 56 && u < 63) return LIME[3];
    if (buddy === "aira" && Math.abs(u - 32 - r * 0.2) < 2) return LIME[1];
    return wear.shirt[shade];
  });
  sheet.ink();
}

/** The head from the sheet, turned about the neck. `behind` is the hair and ribbon that hang below the chin. */
function head(sheet: Sheet, buddy: Buddy, neck: Point, nod: number, behind: boolean, blink: boolean, floor: number) {
  const { neck: [nx, ny], wide, cells } = HEADS[buddy];
  const [left, right, left2, right2, top, bottom] = EYES[buddy];
  const turn = ((180 - nod) * Math.PI) / 180;
  const [sin, cos] = [Math.sin(turn), Math.cos(turn)];
  const drape = buddy === "aira" || buddy === "ryo"; // a scarf and headphones lie over the jacket
  sheet.fill(neck, 200, (x, y) => {
    if (y + neck[1] > floor) return; // long hair rests on the floor
    const [i, j] = [Math.round((x * cos + y * sin) / PIXEL + nx), Math.round((-x * sin + y * cos) / PIXEL + ny)];
    if (i < 0 || j < 0 || i >= wide || j >= cells.length) return;
    if ((j > ny && !drape) !== behind) return;
    if (blink && j >= top && j <= bottom && ((i >= left && i <= right) || (i >= left2 && i <= right2))) return j === bottom - 1 ? INK : SKIN[2];
    return cells[j][i] || undefined;
  });
  sheet.lay();
}

const IRON = ramp("#2f3a5c", "#56648f", "#93a4d6");
const PLATE = ramp("#8c2f1c", "#d9512c", "#ff8b4d");

/** A straight bar, band or cable, with no round ends to it. */
const rod = (sheet: Sheet, a: Point, b: Point, wide: number, colors: Ramp) => limb(sheet, a, b, () => wide, colors);

function dumbbell(sheet: Sheet, at: Point, angle: number, far: boolean) {
  const [iron, plate] = far ? [further(IRON), further(PLATE)] : [IRON, PLATE];
  rod(sheet, reach(at, angle, -13), reach(at, angle, 13), 3.4, iron);
  sheet.ink();
  for (const side of [-15, 15]) {
    rod(sheet, reach(at, angle, side - 3), reach(at, angle, side + 3), 10, plate);
    sheet.ink();
  }
}

/** Everything in their hands. The far hand's dumbbell is drawn earlier, behind the body. */
function gear(sheet: Sheet, { hold, line }: Move, hands: Point[], angles: number[], front: boolean, feet: Point[]) {
  const middle: Point = [(hands[0][0] + hands[1][0]) / 2, (hands[0][1] + hands[1][1]) / 2];
  if (line) {
    const from = hold === "pole" && front ? [middle] : front ? hands : [hands[1]];
    from.forEach((hand, i) => {
      const side = i ? 1 : -1;
      const to: Point = line === "up" ? [front ? hand[0] : hand[0] + 24, hand[1] - 400]
        : line === "front" ? [hand[0] + 400, hand[1] + 30]
          : line === "sides" ? [hand[0] + side * 260, hand[1] - 130] : feet[i];
      rod(sheet, hand, to, line === "feet" ? 3 : 1.7, line === "feet" ? LIME : IRON);
      sheet.ink();
    });
  }
  if (hold === "one") dumbbell(sheet, middle, 0, false);
  if (hold === "dumbbells" || hold === "near") (front ? [0, 1] : [1]).forEach((i) => dumbbell(sheet, hands[i], angles[i] + 90, false));
  if (hold === "band") {
    rod(sheet, hands[0], hands[1], 3, LIME);
    sheet.ink();
  }
  if (hold === "barbell" || hold === "pole") {
    const plates = hold === "barbell";
    if (!front) {
      if (plates) sheet.fill(hands[1], 30, (x, y) => {
        const far = Math.hypot(x, y);
        return far > 27 ? undefined : far < 5 ? IRON[3] : Math.abs(far - 17) < 1.5 ? PLATE[1] : PLATE[tone(far / 27, [x / (far || 1), y / (far || 1)])];
      });
      else sheet.fill(hands[1], 6, (x, y) => (Math.hypot(x, y) < 5 ? IRON[3] : undefined));
      sheet.ink();
      return;
    }
    const wide = Math.max(plates ? 92 : 70, hands[1][0] - middle[0] + 22);
    rod(sheet, [middle[0] - wide, middle[1]], [middle[0] + wide, middle[1]], 3.4, IRON);
    sheet.ink();
    if (plates) for (const side of [-1, 1]) {
      rod(sheet, [middle[0] + side * (wide - 14), middle[1] - 21], [middle[0] + side * (wide - 14), middle[1] + 21], 6, PLATE);
      sheet.ink();
    }
  }
}

function props(sheet: Sheet, prop: Move["prop"], front: boolean) {
  const wood = ramp("#7a4425", "#b16c38", "#dd9a57");
  const stone = ramp("#5c6593", "#8a94c0", "#b7c0e2");
  if (prop === "wall") {
    sheet.fill([111, FLOOR - 135], 150, (x, y) => {
      if (Math.abs(x) > 13 || Math.abs(y) > 135) return;
      const row = Math.floor((y + 135) / 20);
      const line = (y + 135) % 20 < PIXEL || Math.abs(x - (row % 2 ? 5 : -5)) < PIXEL / 2;
      return stone[line ? 1 : x < -8 ? 3 : 2];
    });
    sheet.ink(stone[0]);
  }
  if (prop === "bench") {
    for (const x of [-78, 30]) sheet.fill([x, FLOOR - 32], 50, (dx, dy) => (Math.abs(dx) < 5 && Math.abs(dy) < 32 ? IRON[dx < 0 ? 2 : 1] : undefined));
    sheet.fill([-26, FLOOR - BENCH + 8], 120, (x, y) => (Math.abs(x) < 104 && Math.abs(y) < 9 ? wood[y < -4 ? 3 : 2] : undefined));
    sheet.ink(wood[0]);
  }
  if (prop === "rig") {
    for (const x of [-150, 150]) sheet.fill([x, FLOOR - 160], 170, (dx, dy) => (Math.abs(dx) < 6 && Math.abs(dy) < 160 ? IRON[dx < 0 ? 2 : 1] : undefined));
    rod(sheet, [-150, BAR - 4], [150, BAR - 4], 5, IRON);
    sheet.ink(IRON[0]);
  }
  if (prop === "stool") {
    // Facing us, the chair is wide enough to show on both sides, with its back behind them.
    const [middle, leg, seat] = front ? [0, 42, 52] : [-4, 24, 34];
    if (front) {
      sheet.fill([0, FLOOR - 118], 80, (x, y) => (Math.abs(x) < seat - 4 && Math.abs(y) < 40 && (Math.abs(x) > seat - 14 || Math.abs((y + 40) % 32 - 8) < 8) ? wood[y < -34 ? 3 : 1] : undefined));
      sheet.ink(wood[0]);
    }
    for (const side of [-1, 1]) {
      sheet.fill([middle + side * leg, FLOOR - 34], 50, (x, y) => (Math.abs(x) < 5 && Math.abs(y) < 32 ? wood[side < 0 ? 2 : 1] : undefined));
    }
    sheet.fill([middle, FLOOR - 74], 60, (x, y) => (Math.abs(x) < seat && Math.abs(y) < 8 ? wood[y < -3 ? 3 : 2] : undefined));
    sheet.ink(wood[0]);
  }
}

/** One picture of a buddy. `t` is how far through the movement it is, and `clock` moves the eyes, in seconds. */
export function sprite(buddy: Buddy, move: Move, t: number, clock: number): Uint32Array {
  const sheet = new Sheet();
  const front = move.view === "front";
  const pose = between(move, t);
  const body = joints(pose, front, move.prop);
  const lying = Math.abs(pose.torso - 180) > 45;
  sheet.shift(lying ? (pose.torso > 180 ? 34 : -34) : front ? 0 : -8, body.drop);
  const floor = FLOOR + 2 - body.drop;
  const onBack = pose.torso > 225;
  const chin = reach(body.neck, pose.torso, 3);
  const bench = move.prop === "bench";
  if (onBack) chin[1] = (bench ? 20 : FLOOR - body.drop) - LIFT[buddy];
  const blink = clock % 3.4 < 0.14;
  head(sheet, buddy, chin, body.nod, true, false, floor);
  const reachArm = (i: number) => arm(sheet, buddy, body.arms[i], pose.arms[i][1], !front && i === 0);
  if (!front) reachArm(0);
  const angles = pose.arms.map(([, lower]) => lower);
  const hands = body.arms.map(([, , hand], i) => reach(hand, angles[i], 5));
  if (!front && move.hold === "dumbbells") dumbbell(sheet, hands[0], angles[0] + 90, true);
  body.legs.forEach((points, i) => leg(sheet, buddy, points, pose.legs[i][1], front, i));
  torso(sheet, buddy, pose.torso, front);
  const raised = (i: number) => body.arms[i][2][1] < body.arms[i][0][1]; // a raised arm passes in front of the hair
  if (front) [0, 1].forEach((i) => raised(i) || reachArm(i));
  head(sheet, buddy, chin, body.nod, false, blink, floor);
  if (front) [0, 1].forEach((i) => raised(i) && reachArm(i));
  if (move.hold === "hips") dumbbell(sheet, reach([0, 0], pose.torso - 90, onBack ? 24 : -24), 0, false);
  if (move.hold || move.line) gear(sheet, move, hands, angles, front, body.legs.map((points) => points[2]));
  if (move.prop === "sled") {
    const [, , foot] = body.legs[1];
    const lean = pose.legs[1][1];
    const at = reach(foot, lean, 16);
    rod(sheet, reach(at, lean + 90, -34), reach(at, lean + 90, 34), 5, IRON);
    sheet.ink();
  }
  // Hands close round what they hold.
  if (!front) reachArm(1);
  sheet.sticker(PAPER);

  // The floor's shadow and whatever they lean or sit on go behind them.
  const behind = new Sheet();
  const shadow = hex("#141232");
  const wide = lying ? 140 : 80;
  behind.fill([0, FLOOR], 160, (x, y) => ((x / wide) ** 2 + (y / 11) ** 2 < 1 && (Math.round(x / PIXEL) + Math.round(y / PIXEL)) % 2 === 0 ? shadow : undefined));
  behind.lay();
  props(behind, move.prop, front);
  if (onBack && !bench) {
    // A pillow, so the head has somewhere to rest.
    behind.fill([body.neck[0] + 34 - 58, FLOOR - 8], 60, (x, y) => ((x / 50) ** 4 + (y / 13) ** 4 < 1 ? LIME[y < -5 ? 3 : y > 4 ? 1 : 2] : undefined));
    behind.ink();
  }
  sheet.pixels.forEach((color, at) => color && (behind.pixels[at] = color));
  return behind.pixels;
}

/** Just the face, for choosing a buddy. */
export function face(buddy: Buddy): { wide: number; high: number; pixels: Uint32Array } {
  const { cells, wide } = HEADS[buddy];
  return { wide, high: cells.length, pixels: Uint32Array.from(cells.flat()) };
}
