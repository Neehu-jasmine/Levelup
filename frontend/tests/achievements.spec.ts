import { readFile } from "node:fs/promises";
import { expect, type Page, test } from "@playwright/test";
import { newPlayer } from "./player";

/** A player who has kept a habit today, which earns the first card. */
async function firstCard(page: Page) {
  await newPlayer(page);
  const answer = await page.request.post("/api/v1/habits", { data: { category: "meditation", target: 5, times: 3 } });
  const { habits } = await answer.json();
  await page.request.put(`/api/v1/habits/${habits.today[0].id}/log`, { data: { day: habits.day, amount: 5 } });
  await page.reload();
  const reveal = page.getByRole("dialog", { name: "Achievement unlocked" });
  await expect(reveal.getByRole("img", { name: "Day one. First Mission" })).toBeVisible();
  return reveal;
}

/** The size of a PNG, and whether it can be see-through. */
const measure = (file: Buffer) => ({ width: file.readUInt32BE(16), height: file.readUInt32BE(20), clear: file[25] === 6 });

test("a card is revealed once, and saved in three sizes", async ({ page }) => {
  const reveal = await firstCard(page);
  for (const [name, width, height] of [["Story", 1080, 1920], ["Square", 1080, 1080], ["Sticker", 1380, 1830]] as const) {
    await reveal.getByText(name, { exact: true }).click();
    await expect(reveal.getByRole("img", { name: "First Mission as a picture to share" })).toHaveAttribute("width", String(width));
    const [download] = await Promise.all([page.waitForEvent("download"), reveal.getByRole("button", { name: "Download" }).click()]);
    expect(download.suggestedFilename()).toBe(`levelup-consistency-1-${name.toLowerCase()}.png`);
    const file = await readFile(await download.path());
    expect(measure(file)).toEqual({ width, height, clear: true });
    // Only the sticker has nothing at all in its corner.
    const corner = await page.evaluate(async (bytes) => {
      const picture = await createImageBitmap(new Blob([new Uint8Array(bytes)]));
      const pen = new OffscreenCanvas(1, 1).getContext("2d")!;
      pen.drawImage(picture, 0, 0);
      return pen.getImageData(0, 0, 1, 1).data[3];
    }, [...file]);
    expect(corner).toBe(name === "Sticker" ? 0 : 255);
  }
  await reveal.getByRole("button", { name: "See my cards" }).click();
  await expect(reveal).toBeHidden();
  await expect(page.getByText("1 of 26 cards in your collection")).toBeVisible();
  await page.reload();
  await page.waitForTimeout(1200);
  await expect(reveal).toBeHidden();
});

test("the share button sends the picture itself, and only after a tap", async ({ page }) => {
  await page.addInitScript(() => {
    const sent: unknown[] = [];
    Object.assign(window, { sent });
    Object.assign(navigator, {
      canShare: () => true,
      share: async ({ files, text }: ShareData) => void sent.push([files![0].name, files![0].type, files![0].size > 50_000, text]),
    });
  });
  const reveal = await firstCard(page);
  const sent = () => page.evaluate(() => (window as unknown as { sent: unknown[] }).sent);
  await expect(reveal.getByRole("button", { name: "Share" })).toBeEnabled();
  expect(await sent()).toEqual([]);
  await reveal.getByRole("button", { name: "Share" }).click();
  await expect.poll(sent).toEqual([["levelup-consistency-1-story.png", "image/png", true, "I unlocked First Mission in LEVELUP. http://localhost:8765"]]);
});

test("the collection shows progress and opens each card", async ({ page }) => {
  const reveal = await firstCard(page);
  await reveal.getByRole("button", { name: "Carry on" }).click();
  await page.getByRole("button", { name: "You", exact: true }).click();
  const streak = page.getByRole("region", { name: "Habit streak" });
  await expect(streak.getByRole("listitem")).toHaveCount(8);
  await expect(streak.getByRole("button", { name: /Week One Conquered/ })).toContainText("1 of 7");
  await streak.getByRole("button", { name: /Week One Conquered/ }).click();
  await expect(page.getByRole("dialog").getByRole("button", { name: "Download" })).toBeHidden();
  await page.getByRole("dialog").getByRole("button", { name: "Close" }).click();
  await streak.getByRole("button", { name: /First Mission/ }).click();
  await expect(page.getByRole("dialog").getByRole("button", { name: "Download" })).toBeEnabled();
  // Nothing sticks out at the side.
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
});
