import { type AchievementCard, headlineOf, type Line, messageOf } from "./achievements";
import type { Rarity, Slug } from "./api";
import type { AvatarSlug } from "./avatar";
import { load, wrap } from "./card";
import { shortDay } from "./dates";
import { t } from "./text";

/** Whose card it is. */
export type Owner = { name: string; avatar: AvatarSlug; universe: Slug };
export type Format = "story" | "square" | "sticker";
type Pen = CanvasRenderingContext2D;
type Prop = "flame" | "dumbbell" | "shoe" | "drop" | "moon" | "scroll" | "trophy";
type Theme = { bright: string; mid: string; dark: string; night: string; prop: Prop };

export const CARD = { width: 840, height: 1140 };
const INK = "#17122b";
const PAPER = "#fff3dc";
const DOT = 4; // the side of one pixel of the pixel art

export const THEMES: Record<Line, Theme> = {
  consistency: { bright: "#ffc53d", mid: "#e8791f", dark: "#a8401c", night: "#2a1012", prop: "flame" },
  fitness: { bright: "#ff7a66", mid: "#c9303c", dark: "#7a1836", night: "#260a1c", prop: "dumbbell" },
  walking: { bright: "#a8e84a", mid: "#4f9e34", dark: "#23623a", night: "#0b2418", prop: "shoe" },
  hydration: { bright: "#5cd8ff", mid: "#2380cf", dark: "#164a94", night: "#07183a", prop: "drop" },
  recovery: { bright: "#7be8cf", mid: "#2b9088", dark: "#134a63", night: "#04142e", prop: "moon" },
  quests: { bright: "#cfa8ff", mid: "#7a48d0", dark: "#43258a", night: "#150a33", prop: "scroll" },
  special: { bright: "#ff8fc4", mid: "#b03488", dark: "#5e1c66", night: "#210a2c", prop: "trophy" },
};
export const STARS: Record<Rarity, number> = { common: 1, uncommon: 2, rare: 3, epic: 4, legendary: 5 };
const POSES = ["happy", "ready", "fierce", "proud"];
const SIDEKICKS: Line[] = ["consistency", "walking", "special"]; // the dog comes along
const STAR = ["..#..", "..#..", "#####", ".###.", ".#.#."];
const SPARK = ["..#..", "..#..", "##.##", "..#..", "..#.."];
const LAUREL = [
  "......##..", ".....###..", ".....##.#.", ".##....##.", ".###..###.", "..##..#...", "#....#..##", "##...#.###", "###..#.##.", ".##.#.....",
  "....#..##.", ".#..#.####", "###.#.##..", ".###.#....", "..##.#.##.", "......####", ".####..##.", "..####....", "......##..",
];

const pictures = new Map<string, Promise<HTMLImageElement>>();
function picture(name: string) {
  if (!pictures.has(name)) {
    pictures.set(name, load(name).catch((error) => {
      pictures.delete(name); // so that the next try asks again
      throw error;
    }));
  }
  return pictures.get(name)!;
}

function fonts() {
  const root = getComputedStyle(document.body);
  return { sans: root.getPropertyValue("--font-sans"), pixel: root.getPropertyValue("--font-pixel") };
}

function board(width: number, height: number) {
  const canvas = document.createElement("canvas");
  [canvas.width, canvas.height] = [width, height];
  return { canvas, pen: canvas.getContext("2d")! };
}

/** A box with corners cut in steps, like the corners of a big pixel. */
function stepped(pen: Pen, x: number, y: number, width: number, height: number, cut: number) {
  const [right, low, half] = [x + width, y + height, cut / 2];
  pen.beginPath();
  for (const [a, b] of [
    [x + cut, y], [right - cut, y], [right - cut, y + half], [right - half, y + half], [right - half, y + cut], [right, y + cut],
    [right, low - cut], [right - half, low - cut], [right - half, low - half], [right - cut, low - half], [right - cut, low],
    [x + cut, low], [x + cut, low - half], [x + half, low - half], [x + half, low - cut], [x, low - cut],
    [x, y + cut], [x + half, y + cut], [x + half, y + half], [x + cut, y + half],
  ]) pen.lineTo(a, b);
  pen.closePath();
}

function sign(pen: Pen, rows: string[], x: number, y: number, dot: number, color: string, mirrored = false) {
  pen.fillStyle = color;
  rows.forEach((row, j) => [...row].forEach((on, i) => {
    if (on === "#") pen.fillRect(x + (mirrored ? row.length - 1 - i : i) * dot, y + j * dot, dot, dot);
  }));
}

/** One line in the biggest size that fits. Returns its width and size. */
function line(pen: Pen, text: string, x: number, y: number, width: number, size: number, font: string, weight = 700) {
  do pen.font = `${weight} ${size}px ${font}`;
  while (pen.measureText(text).width > width && --size > 14);
  pen.fillText(text, x, y);
  return { size, width: pen.measureText(text).width };
}

/** Without a player it is a card nobody has unlocked yet. */
async function drawFace(pen: Pen, card: AchievementCard, owner: Owner, open: boolean) {
  const theme = THEMES[card.line];
  const { sans, pixel } = fonts();
  const headline = headlineOf(card).toLocaleUpperCase();
  const step = POSES.length - 1 + STARS[card.rarity] + card.milestone;
  const pose = card.line === "consistency" ? POSES[[1, 3, 5, 7, 14, 30, 50, 100].indexOf(card.milestone) % 4] : POSES[(STARS[card.rarity] + 1) % 4];
  await Promise.allSettled([
    document.fonts.load(`700 40px ${pixel}`, `${headline}${owner.name}${card.title}`),
    document.fonts.load(`600 40px ${sans}`, `${headline}${owner.name}`),
  ]);
  const [figure, prop, dog, logo, ...icons] = await Promise.all(
    [`card-${owner.avatar}-${pose}`, `card-${theme.prop}`, "card-dog", "logo-half", "card-dumbbell", "card-shoe", "card-drop", "card-moon"].map(picture),
  );
  const { width, height } = CARD;
  const legendary = card.rarity === "legendary";

  // The frame.
  stepped(pen, 0, 0, width, height, 48);
  pen.fillStyle = INK;
  pen.fill();
  stepped(pen, 8, 8, width - 16, height - 16, 44);
  const metal = pen.createLinearGradient(0, 0, width, height);
  if (legendary) ["#fff0a8", "#ff9d5c", "#ff8fc4", "#a58bff", "#5cd8ff", "#a8e84a", "#ffe27a"].forEach((color, n) => metal.addColorStop(n / 6, color));
  else [theme.bright, "#ffffff", theme.bright, theme.mid].forEach((color, n) => metal.addColorStop([0, 0.12, 0.3, 1][n], color));
  pen.fillStyle = metal;
  pen.fill();
  stepped(pen, 28, 28, width - 56, height - 56, 36);
  pen.fillStyle = INK;
  pen.fill();
  stepped(pen, 34, 34, width - 68, height - 68, 32);
  pen.fillStyle = PAPER;
  pen.fill();

  // The window with the player in it.
  const box = { x: 56, y: 56, width: 728, height: 584 };
  pen.save();
  stepped(pen, box.x, box.y, box.width, box.height, 24);
  pen.clip();
  const air = pen.createLinearGradient(0, box.y, 0, box.y + box.height);
  air.addColorStop(0, theme.dark);
  air.addColorStop(1, theme.mid);
  pen.fillStyle = air;
  pen.fillRect(box.x, box.y, box.width, box.height);
  scenery(pen, box, theme, step % 3, legendary);
  pen.imageSmoothingEnabled = false;
  const put = (image: HTMLImageElement, x: number, bottom: number) => outlined(pen, image, x, bottom - image.height * DOT, DOT, "#fff8e2");
  const low = box.y + box.height;
  const helper = SIDEKICKS.includes(card.line);
  put(prop, 770 - prop.width * DOT, helper ? 384 : 480);
  if (helper) put(dog, 624, low + 96);
  put(figure, pose === "proud" ? 62 : 64, low);
  pen.restore();
  stepped(pen, box.x, box.y, box.width, box.height, 24);
  pen.lineWidth = 6;
  pen.strokeStyle = INK;
  pen.stroke();

  // The level, on a tab that cuts into the window.
  pen.beginPath();
  for (const [x, y] of [[40, 48], [404, 48], [404, 76], [388, 76], [388, 104], [372, 104], [372, 144], [40, 144]]) pen.lineTo(x, y);
  pen.closePath();
  pen.fillStyle = PAPER;
  pen.fill();
  const filled = open ? Math.max(1, Math.round(card.unlocked!.part * 10)) : 0;
  for (let n = 0; n < 10; n++) {
    pen.fillStyle = n < filled ? theme.mid : "#d9c8ac";
    pen.fillRect(60 + n * 30, 60, 24, 24);
  }
  pen.textBaseline = "alphabetic";
  pen.textAlign = "left";
  pen.fillStyle = INK;
  line(pen, t("Level {n}", { n: open ? card.unlocked!.level : "?" }).toLocaleUpperCase(), 60, 130, 290, 46, pixel);
  pen.imageSmoothingEnabled = true;
  outlined(pen, logo, 474, 72, 296 / logo.width, INK, 5);

  // What it is for.
  pen.fillStyle = INK;
  line(pen, `LEVELUP QUEST #${String(card.number).padStart(4, "0")}`, 60, 694, 420, 36, pixel);
  for (let n = 0; n < 5; n++) sign(pen, STAR, 612 + n * 34, 668, 5.2, n < STARS[card.rarity] ? theme.mid : "#dccbb0");
  pen.fillStyle = "#17122b33";
  for (let x = 60; x < 780; x += 12) pen.fillRect(x, 710, 6, 4);

  pen.textAlign = "center";
  // Letters of Indian scripts reach far above and below the line, so the height counts as much as the width.
  let size = 112;
  let ink: TextMetrics;
  do {
    pen.font = `700 ${size}px ${pixel}`;
    ink = pen.measureText(headline);
  } while ((ink.width > 560 || ink.actualBoundingBoxAscent + ink.actualBoundingBoxDescent > 98) && --size > 14);
  const wide = ink.width;
  pen.beginPath();
  for (const [x, y] of [[420 - wide / 2 - 18, 748], [420 + wide / 2 + 26, 734], [420 + wide / 2 + 12, 806], [420 - wide / 2 - 30, 816]]) pen.lineTo(x, y);
  pen.closePath();
  pen.fillStyle = theme.bright;
  pen.fill();
  pen.fillStyle = INK;
  pen.fillText(headline, 420, 777 + (ink.actualBoundingBoxAscent - ink.actualBoundingBoxDescent) / 2);
  line(pen, `${card.title.toUpperCase()}!`, 420, 872, 570, 52, pixel);
  sign(pen, LAUREL, 56, 752, 6, theme.dark, true);
  sign(pen, LAUREL, 724, 752, 6, theme.dark);

  // Whose it is.
  stepped(pen, 60, 896, 720, 84, 20);
  pen.fillStyle = INK;
  pen.fill();
  pen.fillStyle = theme.bright;
  for (const [x, turn] of [[84, 1], [728, -1]]) for (let n = 0; n < 2; n++) chevron(pen, x + n * 16, 924, turn);
  pen.fillStyle = "#ffffff";
  pen.textBaseline = "middle";
  line(pen, open ? owner.name : "? ? ?", 420, 938, 560, 56, pixel);

  // Habits on the left, the day on the right.
  pen.imageSmoothingEnabled = true;
  pen.imageSmoothingQuality = "high";
  icons.forEach((icon, n) => {
    const size = Math.min(66 / icon.width, 62 / icon.height);
    pen.drawImage(icon, 96 + n * 88 - (icon.width * size) / 2, 1040 - (icon.height * size) / 2, icon.width * size, icon.height * size);
  });
  pen.fillStyle = "#17122b44";
  for (let y = 1006; y < 1076; y += 12) pen.fillRect(440, y, 4, 6);
  stepped(pen, 468, 1002, 312, 76, 16);
  pen.fillStyle = theme.bright;
  pen.fill();
  pen.lineWidth = 5;
  pen.strokeStyle = INK;
  pen.stroke();
  pen.fillStyle = INK;
  const day = open ? `${shortDay(card.unlocked!.on)} ${card.unlocked!.on.slice(0, 4)}` : t("Locked");
  line(pen, day.toLocaleUpperCase(), 624, 1041, 276, 40, pixel);
}

/** A picture with a line all round it, so that it stands out from any background. */
function outlined(pen: Pen, image: HTMLImageElement, x: number, y: number, dot: number, color: string, thick = dot) {
  const { canvas: shape, pen: ink } = board(image.width, image.height);
  ink.drawImage(image, 0, 0);
  ink.globalCompositeOperation = "source-in";
  ink.fillStyle = color;
  ink.fillRect(0, 0, image.width, image.height);
  const [width, height] = [image.width * dot, image.height * dot];
  for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, 1], [1, -1], [-1, -1]]) pen.drawImage(shape, x + a * thick, y + b * thick, width, height);
  pen.drawImage(image, x, y, width, height);
}

function chevron(pen: Pen, x: number, y: number, turn: number) {
  for (let n = 0; n < 5; n++) pen.fillRect(x + (turn > 0 ? 2 - Math.abs(2 - n) : Math.abs(2 - n)) * 6, y + n * 6, 6, 6);
}

/** Behind the player: rays, a big arrow or steps going up, always on a grid of small squares. */
function scenery(pen: Pen, box: { x: number; y: number; width: number; height: number }, theme: Theme, kind: number, legendary: boolean) {
  const { x, y, width, height } = box;
  const low = y + height;
  if (kind === 0 || legendary) {
    pen.fillStyle = `${theme.bright}40`;
    for (let n = 0; n < 12; n++) {
      const [a, b] = [(n / 12) * Math.PI * 2, ((n + 0.5) / 12) * Math.PI * 2];
      pen.beginPath();
      pen.moveTo(x + 350, y + 330);
      pen.lineTo(x + 350 + Math.cos(a) * 900, y + 330 + Math.sin(a) * 900);
      pen.lineTo(x + 350 + Math.cos(b) * 900, y + 330 + Math.sin(b) * 900);
      pen.fill();
    }
  }
  if (kind === 1) {
    pen.fillStyle = `${theme.bright}55`;
    for (let n = 0; n < 9; n++) pen.fillRect(x + 180 - n * 28 + 112, y + 60 + n * 28, 56 * n + 56, 28);
    pen.fillRect(x + 236, y + 312, 168, 300);
  }
  if (kind === 2) {
    pen.fillStyle = `${theme.bright}38`;
    for (let n = 0; n < 9; n++) pen.fillRect(x + n * 84, low - 70 - n * 50, 84, 70 + n * 50);
  }
  pen.fillStyle = "#ffffff14";
  for (let a = x; a < x + width; a += 28) pen.fillRect(a, y, 2, height);
  for (let b = y; b < low; b += 28) pen.fillRect(x, b, width, 2);
  for (const [a, b, dot] of [[40, 120, 6], [600, 330, 5], [420, 110, 5], [690, 150, 4], [30, 330, 4]]) sign(pen, SPARK, x + a, y + b, dot, "#fff8d6");
}

/** The card by itself, on a canvas that is already on the page or a new one. */
export async function drawCardOn(canvas: HTMLCanvasElement, card: AchievementCard, owner: Owner, scale: number) {
  const { canvas: ready, pen } = board(CARD.width * scale, CARD.height * scale);
  pen.scale(scale, scale);
  await drawFace(pen, card, owner, card.unlocked !== null);
  // Drawn in one go at the end, so that two drawings at the same time cannot mix.
  [canvas.width, canvas.height] = [ready.width, ready.height];
  canvas.getContext("2d")!.drawImage(ready, 0, 0);
}

export const SIZES: Record<Format, [number, number]> = { story: [1080, 1920], square: [1080, 1080], sticker: [1380, 1830] };

/** The picture a player can keep or send. It is made on their own device and goes nowhere by itself. */
export async function drawPicture(card: AchievementCard, owner: Owner, format: Format): Promise<Blob> {
  const [width, height] = SIZES[format];
  const { canvas, pen } = board(width, height);
  const face = document.createElement("canvas");
  await drawCardOn(face, card, owner, format === "sticker" ? 1.5 : 1);
  if (format === "sticker") {
    // A white edge all round, as if it had been cut out, on nothing at all.
    stepped(pen, 26, 26, width - 52, height - 52, 82);
    pen.fillStyle = "#ffffff";
    pen.fill();
    pen.drawImage(face, (width - face.width) / 2, (height - face.height) / 2);
  } else if (format === "square") {
    await backdrop(pen, width, height, card, owner);
    pen.imageSmoothingQuality = "high";
    const tall = 960;
    const wide = (face.width / face.height) * tall;
    pen.drawImage(face, (width - wide) / 2, 34, wide, tall);
    await corners(pen, card, 34, 760);
    address(pen, width / 2, 1046);
  } else {
    await backdrop(pen, width, height, card, owner);
    await words(pen, card, face);
  }
  return new Promise((done, fail) => canvas.toBlob((blob) => (blob ? done(blob) : fail(new Error(t("The picture couldn’t be drawn.")))), "image/png"));
}

/** The player's own world at night, in the colours of the card. */
async function backdrop(pen: Pen, width: number, height: number, { line: kind }: AchievementCard, { universe }: Owner) {
  const theme = THEMES[kind];
  const [sky, ground] = await Promise.all([`sky-${universe}`, `ground-${universe}`].map(picture));
  const cover = Math.max(width / sky.width, height / sky.height);
  pen.drawImage(sky, (width - sky.width * cover) / 2, (height - sky.height * cover) / 2, sky.width * cover, sky.height * cover);
  const wide = height > width ? 2300 : 1700;
  const tall = (ground.height / ground.width) * wide;
  pen.drawImage(ground, (width - wide) / 2, height - tall * 0.8, wide, tall);
  const shade = pen.createLinearGradient(0, 0, 0, height);
  [`${theme.night}f0`, `${theme.night}b8`, `${theme.night}e6`].forEach((color, n) => shade.addColorStop(n / 2, color));
  pen.fillStyle = shade;
  pen.fillRect(0, 0, width, height);
  const glow = pen.createRadialGradient(width / 2, height * 0.46, 100, width / 2, height * 0.46, width * 0.85);
  glow.addColorStop(0, `${theme.bright}88`);
  glow.addColorStop(1, `${theme.bright}00`);
  pen.fillStyle = glow;
  pen.fillRect(0, 0, width, height);
  pen.fillStyle = "#ffffff0c";
  for (let x = 0; x < width; x += 54) pen.fillRect(x, 0, 2, height);
  for (let y = 0; y < height; y += 54) pen.fillRect(0, y, width, 2);
}

async function corners(pen: Pen, { line: kind }: AchievementCard, x: number, y: number) {
  const theme = THEMES[kind];
  const prop = await picture(`card-${theme.prop}`);
  pen.imageSmoothingEnabled = false;
  const size = 2;
  pen.drawImage(prop, x + 60 - prop.width, y - prop.height * size, prop.width * size, prop.height * size);
  pen.drawImage(prop, 1080 - x - 60 - prop.width, 330 - prop.height * size, prop.width * size, prop.height * size);
  pen.imageSmoothingEnabled = true;
  for (const [a, b, dot] of [[56, 180, 10], [118, 330, 6], [40, 480, 7], [960, 560, 7], [1000, 740, 10], [930, 880, 6], [80, 900, 7]]) sign(pen, SPARK, a, b, dot, theme.bright);
}

/** Everything that matters stays out of the top and bottom, where Instagram and WhatsApp put their buttons. */
async function words(pen: Pen, card: AchievementCard, face: HTMLCanvasElement) {
  const theme = THEMES[card.line];
  const { sans, pixel } = fonts();
  const logo = await picture("logo");
  const middle = 540;
  const message = messageOf(card);
  const cheer = t("Keep going, Champion!");
  const title = t("Achievement unlocked").toLocaleUpperCase();
  await Promise.allSettled([document.fonts.load(`600 40px ${sans}`, message + cheer), document.fonts.load(`700 40px ${pixel}`, title)]);
  pen.drawImage(logo, middle - 250, 96, 500, (logo.height / logo.width) * 500);
  pen.textAlign = "center";
  pen.textBaseline = "alphabetic";
  pen.fillStyle = "#fff8e6";
  const { width } = line(pen, title, middle, 312, 780, 76, pixel);
  for (const side of [-1, 1]) sign(pen, SPARK, middle + side * (width / 2 + 56) - 20, 268, 8, theme.bright);
  pen.drawImage(face, middle - CARD.width / 2, 350);
  for (const [a, b, dot] of [[34, 520, 10], [70, 900, 7], [28, 1290, 9], [1000, 640, 8], [1010, 1080, 10], [984, 1400, 7]]) sign(pen, SPARK, a, b, dot, theme.bright);
  pen.fillStyle = "#ffffff";
  pen.font = `600 50px ${sans}`;
  const rows = wrap(pen, message, 900);
  rows.forEach((row, n) => pen.fillText(row, middle, 1562 + n * 62));
  pen.fillStyle = theme.bright;
  line(pen, cheer, middle, 1562 + rows.length * 62 + 8, 900, 58, pixel);
  address(pen, middle, 1800);
}

function address(pen: Pen, x: number, y: number) {
  const { sans } = fonts();
  pen.textAlign = "center";
  pen.textBaseline = "alphabetic";
  pen.fillStyle = "#ffffffd0";
  line(pen, `${location.host} · ${t("a fan project")}`, x, y, 900, 32, sans, 500);
}
