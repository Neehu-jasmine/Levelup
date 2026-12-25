import { MENTOR_ART } from "@/components/Portrait";
import type { Slug } from "./api";
import { t } from "./text";

const [WIDTH, HEIGHT] = [1080, 1350];
const PANEL = { x: 56, y: 800, width: 968, height: 440 };
const LONGEST_EXCUSE = 90;
const MENTOR_HEIGHT: Record<Slug, number> = { naruto: 640, avengers: 470, harry_potter: 640 };

export type Card = { universe: Slug; mentor: string; excuse: string; line: string };

/** Draws the card on the player's own device. The picture goes nowhere until they share it. */
export async function drawCard({ universe, mentor, excuse, line }: Card): Promise<Blob> {
  const canvas = document.createElement("canvas");
  [canvas.width, canvas.height] = [WIDTH, HEIGHT];
  const pen = canvas.getContext("2d")!;
  const style = getComputedStyle(document.querySelector(`[data-world="${universe}"]`)!);
  const colour = (name: string) => style.getPropertyValue(`--${name}`);
  const root = getComputedStyle(document.body);
  const [sans, pixel] = [root.getPropertyValue("--font-sans"), root.getPropertyValue("--font-pixel")];
  // Fonts for Indian scripts only load once some text needs them. One that is missing on this
  // device must not stop the picture, because the next font in the list takes over.
  await Promise.allSettled([document.fonts.load(`600 40px ${sans}`, excuse + line), document.fonts.load(`700 40px ${pixel}`, mentor)]);
  const [sky, ground, figure, logo] = await Promise.all(
    [`sky-${universe}`, `ground-${universe}`, MENTOR_ART[universe], "logo-half"].map(load),
  );

  const cover = Math.max(WIDTH / sky.width, 960 / sky.height);
  pen.fillStyle = colour("night");
  pen.fillRect(0, 0, WIDTH, HEIGHT);
  pen.drawImage(sky, (WIDTH - sky.width * cover) / 2, 0, sky.width * cover, sky.height * cover);
  const groundWidth = 1900;
  const groundHeight = (ground.height / ground.width) * groundWidth;
  pen.drawImage(ground, (WIDTH - groundWidth) / 2, 960 - groundHeight, groundWidth, groundHeight);
  const tall = MENTOR_HEIGHT[universe];
  const wide = (figure.width / figure.height) * tall;
  pen.drawImage(figure, (WIDTH - wide) / 2, PANEL.y + 24 - tall, wide, tall);
  const logoWidth = 400;
  pen.drawImage(logo, 48, 40, logoWidth, (logo.height / logo.width) * logoWidth);

  const { x, y, width, height } = PANEL;
  const box = (inset: number, fill: string) => {
    pen.fillStyle = fill;
    pen.fillRect(x + inset, y + inset, width - 2 * inset, height - 2 * inset);
  };
  pen.fillStyle = colour("deep");
  pen.fillRect(0, y + 80, WIDTH, HEIGHT);
  box(-10, colour("deep"));
  box(0, colour("edge"));
  box(8, colour("deep"));
  box(16, colour("night"));

  pen.textBaseline = "top";
  const inside = width - 112;
  pen.font = `500 38px ${sans}`;
  pen.fillStyle = colour("soft");
  const said = excuse.length > LONGEST_EXCUSE ? `${excuse.slice(0, LONGEST_EXCUSE).trimEnd()}…` : excuse;
  const quote = wrap(pen, `“${said}”`, inside);
  quote.forEach((row, i) => pen.fillText(row, x + 56, y + 50 + i * 50));

  // The roast takes the biggest size that fits under the excuse.
  const top = y + 50 + quote.length * 50 + 22;
  const room = y + height - 40 - top;
  let size = 66;
  let rows: string[];
  do {
    size -= 2;
    pen.font = `700 ${size}px ${sans}`;
    rows = wrap(pen, line, inside);
  } while (size > 30 && rows.length * size * 1.28 > room);
  pen.fillStyle = colour("ink");
  rows.forEach((row, i) => pen.fillText(row, x + 56, top + i * size * 1.28));

  pen.font = `700 38px ${pixel}`;
  pen.fillStyle = colour("accent");
  pen.fillText(t("Roasted by {mentor}", { mentor }), x, 1256);
  pen.font = `500 27px ${sans}`;
  pen.fillStyle = colour("soft");
  pen.fillText(`${location.host} · ${t("a fan project")}`, x, 1303);
  return new Promise((done, fail) => canvas.toBlob((blob) => (blob ? done(blob) : fail(new Error(t("The picture couldn’t be drawn.")))), "image/png"));
}

async function load(name: string): Promise<HTMLImageElement> {
  const image = new Image();
  image.src = `/art/${name}.webp`;
  await image.decode();
  return image;
}

function wrap(pen: CanvasRenderingContext2D, text: string, width: number): string[] {
  const rows: string[] = [];
  let row = "";
  for (const word of text.split(/\s+/)) {
    const longer = row ? `${row} ${word}` : word;
    if (row && pen.measureText(longer).width > width) {
      rows.push(row);
      row = word;
    } else row = longer;
  }
  return [...rows, row];
}

/** Opens the phone's own share sheet, or saves the picture where there is none. */
export async function shareCard(picture: Blob): Promise<void> {
  const file = new File([picture], "levelup-roast.png", { type: "image/png" });
  if (canShare(file)) {
    await navigator.share({ files: [file] }).catch((error: Error) => {
      if (error.name !== "AbortError") throw error; // They closed the share sheet.
    });
    return;
  }
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = file.name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

export const canShare = (file = new File([""], "roast.png", { type: "image/png" })) => Boolean(navigator.canShare?.({ files: [file] }));
