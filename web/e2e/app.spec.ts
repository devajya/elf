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
