import { expect, type Page, test } from "@playwright/test";
import { newPlayer } from "./player";

const card = (page: Page) => page.getByRole("region", { name: "Today", exact: true });

test("a habit is added, counted, ticked, changed and removed", async ({ page }) => {
  await newPlayer(page);
  await card(page).getByRole("button", { name: "Add a habit" }).click();
  await page.getByRole("button", { name: /^Drink water/ }).click();
  const target = page.getByRole("group", { name: "Glasses a day" });
  for (let n = 0; n < 6; n++) await target.getByRole("button", { name: "Less" }).click();
  await page.getByRole("button", { name: "Start this habit" }).click();
  const water = page.getByRole("region", { name: "Drink water" });
  await expect(water.getByText("0 of 2 glasses")).toBeVisible();

  await page.getByRole("button", { name: /^Something of your own/ }).click();
  await expect(page.getByRole("button", { name: "Start this habit" })).toBeDisabled();
  await page.getByLabel("What do you want to do?").fill("Read ten pages");
  await page.getByText("A number of times a week").click();
  await page.getByRole("button", { name: "Start this habit" }).click();
  await expect(page.getByText("Planned 3 times a week.")).toBeVisible();

  // Two quick taps count as two glasses, on the home screen too.
  await page.getByRole("button", { name: "Home", exact: true }).click();
  await expect(card(page).getByText("0 of 3")).toBeVisible();
  const more = card(page).getByRole("group", { name: "Drink water" }).getByRole("button", { name: "More" });
  await more.click();
  await more.click();
  await card(page).getByRole("button", { name: /Read ten pages/ }).click();
  await expect(card(page).getByText("2 of 3")).toBeVisible();
  // The first habit ever kept brings the first achievement card.
  await page.getByRole("dialog", { name: "Achievement unlocked" }).getByRole("button", { name: "Carry on" }).click();
  await page.reload();
  await expect(card(page).getByText("2 of 2 glasses")).toBeVisible();
  await expect(card(page).getByText("1 thing left today")).toBeVisible();

  await card(page).getByRole("button", { name: "My habits" }).click();
  await water.getByRole("button", { name: "Change this habit" }).click();
  await page.getByRole("button", { name: "More" }).last().click();
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(water.getByText("2 of 3 glasses")).toBeVisible();
  await water.getByRole("button", { name: "Remove this habit" }).click();
  await water.getByRole("button", { name: "Yes, remove it" }).click();
  await expect(water).toBeHidden();
  await expect(page.getByRole("region", { name: "Read ten pages" })).toBeVisible();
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
