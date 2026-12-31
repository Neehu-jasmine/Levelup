import { expect, type Page, test } from "@playwright/test";
import { newPlayer } from "./player";

const card = (page: Page) => page.getByRole("region", { name: "Today", exact: true });

const quest = (page: Page, name: string) => page.getByRole("article", { name, exact: true });

async function addWater(page: Page, glasses = 2) {
  await page.getByRole("button", { name: /^Drink water/ }).click();
  const target = page.getByRole("group", { name: "Glasses a day" });
  for (let n = 8; n > glasses; n--) await target.getByRole("button", { name: "Less" }).click();
  await page.getByRole("button", { name: "Start this habit" }).click();
}

async function addOwn(page: Page, name: string, part: string) {
  await page.getByRole("button", { name: /^Something of your own/ }).click();
  await page.getByLabel("What do you want to do?").fill(name);
  await page.getByText(part, { exact: true }).click();
  await page.getByRole("button", { name: "Start this habit" }).click();
}

const carryOn = (page: Page) => page.getByRole("dialog", { name: "Achievement unlocked" }).getByRole("button", { name: "Carry on" }).click();

test("a habit is added, counted, ticked, changed and removed", async ({ page }) => {
  await newPlayer(page);
  await card(page).getByRole("button", { name: "Add a habit" }).click();
  await addWater(page);
  const water = quest(page, "Drink water");
  await expect(water.getByText("0 of 2 glasses")).toBeVisible();

  await page.getByRole("button", { name: /^Something of your own/ }).click();
  await expect(page.getByRole("button", { name: "Start this habit" })).toBeDisabled();
  await page.getByLabel("What do you want to do?").fill("Read ten pages");
  await page.getByText("A number of times a week").click();
  await page.getByRole("button", { name: "Start this habit" }).click();
  await expect(quest(page, "Read ten pages")).toBeVisible();

  // Two quick taps count as two glasses, on the home screen too.
  await page.getByRole("button", { name: "Home", exact: true }).click();
  await expect(card(page).getByText("0 of 3")).toBeVisible();
  const more = card(page).getByRole("group", { name: "Drink water" }).getByRole("button", { name: "More" });
  await more.click();
  await more.click();
  await card(page).getByRole("button", { name: /Read ten pages/ }).click();
  await expect(card(page).getByText("2 of 3")).toBeVisible();
  // The first habit ever kept brings the first achievement card.
  await carryOn(page);
  await page.reload();
  await expect(card(page).getByText("2 of 2 glasses")).toBeVisible();
  await expect(card(page).getByText("1 thing left today")).toBeVisible();

  await card(page).getByRole("button", { name: "My habits" }).click();
  await water.getByRole("button", { name: "Open Drink water" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Change this habit" }).click();
  await page.getByRole("group", { name: "Glasses a day" }).getByRole("button", { name: "More" }).click();
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(water.getByText("2 of 3 glasses")).toBeVisible();
  await water.getByRole("button", { name: "Open Drink water" }).click();
  await page.getByRole("button", { name: "Remove this habit" }).click();
  await page.getByRole("button", { name: "Yes, remove it" }).click();
  await expect(water).toBeHidden();
  await expect(quest(page, "Read ten pages")).toBeVisible();
});

test("a day of quests pays once, fills up and shows in the calendar", async ({ page }) => {
  await newPlayer(page);
  await card(page).getByRole("button", { name: "Add a habit" }).click();
  await addWater(page, 1);
  await addOwn(page, "Read ten pages", "Morning");
  await addOwn(page, "Call home", "Evening");
  await expect(page.getByRole("region", { name: "Morning" }).getByRole("article")).toHaveCount(2);
  await expect(page.getByRole("region", { name: "Evening" }).getByRole("article")).toHaveCount(1);

  const tick = quest(page, "Call home").getByRole("button", { name: "Call home: done" });
  await tick.click();
  await expect(page.getByText("33%")).toBeVisible();
  await carryOn(page);
  // Taking it back and ticking it again earns nothing more.
  await tick.click();
  await expect(page.getByText("0%", { exact: true })).toBeVisible();
  await tick.click();
  await expect(page.getByRole("status").getByText("+3 XP")).toBeVisible();

  await quest(page, "Read ten pages").getByRole("button", { name: "Read ten pages: done" }).click();
  await quest(page, "Drink water").getByRole("button", { name: "More" }).click();
  await expect(page.getByText("Every quest done. The day is yours!")).toBeVisible();
  await expect(page.getByRole("status").getByText("+14 XP")).toBeVisible();

  await page.getByRole("button", { name: "Calendar" }).click();
  const calendar = page.getByRole("region", { name: "Quest calendar" });
  await expect(calendar.getByRole("button", { name: /3 of 3 done/ })).toHaveAttribute("aria-current", "date");
  await expect(calendar.getByRole("button", { name: "Previous month" })).toBeDisabled();
  await expect(page.getByRole("listitem").filter({ hasText: "Call home" }).getByText("Quest done")).toBeVisible();
  await calendar.getByRole("button", { name: "Next month" }).click();
  await expect(calendar.getByRole("button", { name: "Next month" })).toBeDisabled();
  await page.goBack();
  await quest(page, "Call home").getByRole("button", { name: "Open Call home" }).click();
  await expect(page.getByRole("dialog").getByText("100%")).toBeVisible();
  await expect(page.getByRole("dialog").getByText("No reminder")).toBeVisible();
});

test("a tap right after closing a card is kept when the server is slow", async ({ page }) => {
  await newPlayer(page);
  await card(page).getByRole("button", { name: "Add a habit" }).click();
  await addOwn(page, "Call home", "Evening");
  const tick = quest(page, "Call home").getByRole("button", { name: "Call home: done" });
  await tick.click();
  let answer = () => {};
  const tapped = new Promise<void>((done) => { answer = done; });
  await page.route("**/achievements/seen", async (route) => {
    const response = await route.fetch(); // from before the tap below
    await tapped;
    await route.fulfill({ response });
  });
  await carryOn(page);
  const saved = page.waitForResponse(/habits\/.*\/log/);
  await tick.click();
  await saved;
  const late = page.waitForResponse("**/achievements/seen");
  answer();
  await late;
  await page.waitForTimeout(300);
  await expect(tick).toHaveAttribute("aria-pressed", "false");
});

test("a quest can have a description and a reminder", async ({ page }) => {
  await newPlayer(page);
  await card(page).getByRole("button", { name: "Add a habit" }).click();
  await page.getByRole("button", { name: /^Stretch/ }).click();
  await page.getByLabel("Description, if you like").fill("Hips first");
  await page.getByLabel("Remind me about this quest").check();
  await page.getByLabel("Reminder time").fill("06:45");
  await page.getByRole("button", { name: "Start this habit" }).click();
  await quest(page, "Stretch").getByRole("button", { name: "Open Stretch" }).click();
  await expect(page.getByRole("dialog").getByText("Hips first")).toBeVisible();
  await expect(page.getByRole("dialog").getByText(/Reminder at 6:45/)).toBeVisible();
  // The same kind fits in another part of the day, and only there.
  await page.getByRole("button", { name: "Close" }).click();
  await page.getByRole("button", { name: /^Stretch/ }).last().click();
  await expect(page.getByRole("radio", { name: "Morning" })).toHaveCount(0);
  await expect(page.getByRole("radio", { name: "Evening" })).toBeVisible();
});

test("cheer mode ends the roasts, and can be changed back", async ({ page }) => {
  await newPlayer(page);
  await page.getByRole("button", { name: "Mentor", exact: true }).click();
  await page.getByText("Cheer Mode").click();
  await expect(page.getByText(/your mission is ready/)).toBeVisible();
  await page.getByLabel("Type to your mentor").fill("I will start tomorrow");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByRole("button", { name: /^Start now/ })).toBeVisible();
  await expect(page.getByRole("button", { name: /^Prove it/ })).toBeHidden();
  await page.getByText("Roast Mode").click();
  await page.reload();
  await expect(page.getByRole("radio", { name: /Roast Mode/ })).toBeChecked();
});

test("a tired day makes the mission shorter, and the full one can come back", async ({ page }) => {
  await newPlayer(page);
  await page.getByRole("button", { name: /Recovery Lab/ }).click();
  await page.getByRole("button", { name: "Exhausted" }).click();
  await page.getByRole("button", { name: "Check in", exact: true }).click();
  await expect(page.getByText("Half the rounds, because you’re not fully recovered.")).toBeVisible();
  await page.getByRole("button", { name: "Bring back the full mission" }).click();
  await expect(page.getByText("Half the rounds, because you’re not fully recovered.")).toBeHidden();
});
