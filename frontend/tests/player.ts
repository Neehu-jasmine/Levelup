import type { Page } from "@playwright/test";

export async function newPlayer(page: Page, resolution = "", name = "Asha") {
  await page.goto("/start?world=naruto");
  await page.getByLabel("Nickname").fill(name);
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByText("18 or over").click();
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByLabel("What’s your 2027 resolution?").fill(resolution);
  await page.getByRole("button", { name: "Next" }).click();
  await page.locator("form .gold-key").click();
  await page.waitForURL("**/play/**");
}
