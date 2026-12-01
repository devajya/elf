import { expect, test } from "@playwright/test";

test("calendar shows open and locked days", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Advent of Code 2026/ })).toBeVisible();
  await expect(page.getByTestId("day-3")).toHaveClass(/open/);
  await expect(page.getByTestId("day-3")).toHaveClass(/today/);
  await expect(page.getByTestId("day-4")).toHaveClass(/locked/);
  await page.getByTestId("day-2").click();
  await expect(page).toHaveURL(/#\/day\/2$/);
});

test("day page shows the puzzle and the input", async ({ page }) => {
  await page.goto("/#/day/2");
  await expect(page.getByRole("heading", { level: 1, name: /Day 2: Sleigh Ballast/ })).toBeVisible();
  await expect(page.getByRole("region", { name: "Puzzle" })).toContainText("What is the total weight");
  await expect(page.getByText("Part 2 unlocks when part 1 is correct")).toBeVisible();
  await page.getByRole("tab", { name: "input.txt" }).click();
  await expect(page.getByTestId("input-text")).not.toBeEmpty();
});

test("a locked day shows an error", async ({ page }) => {
  await page.goto("/#/day/9");
  await expect(page.getByText("day 9 is not unlocked yet")).toBeVisible();
});

test("the editor shows the template and saves changes", async ({ page }) => {
  await page.goto("/#/day/1");
  const editor = page.getByTestId("code-editor");
  await expect(editor).toContainText("def part1");
  await editor.click();
  await page.keyboard.press("ControlOrMeta+A");
  await page.keyboard.type("answer = 4242\n");
  await page.keyboard.press("ControlOrMeta+S");
  await expect(page.locator(".save-status")).toHaveText("saved");
  await page.reload();
  await expect(page.getByTestId("code-editor")).toContainText("4242");
});
