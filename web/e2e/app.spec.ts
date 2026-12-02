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

const SUM_SOLUTION = `def part1(data):
    print("adding", len(data.split()), "sacks")
    return sum(map(int, data.split()))


def part2(data):
    return sum(int(x) ** 2 for x in data.split())
`;

async function expectedSum(request: import("@playwright/test").APIRequestContext, day: number) {
  const { input } = await (await request.get(`/api/days/${day}/input`)).json();
  return String(input.split("\n").reduce((n: number, x: string) => n + Number(x), 0));
}

test("run shows print output and the answer", async ({ page, request }) => {
  await request.put("/api/days/2/solution", { data: { code: SUM_SOLUTION } });
  await page.goto("/#/day/2");
  await expect(page.getByTestId("code-editor")).toContainText("adding");
  await page.getByRole("button", { name: /Run part 1/ }).click();
  await expect(page.getByTestId("output-log")).toContainText("adding 200 sacks");
  await expect(page.getByTestId("run-result")).toContainText(await expectedSum(request, 2));
  await expect(page.getByTestId("run-result")).toContainText("part 1 answer");
});

test("stop ends a long run", async ({ page, request }) => {
  await request.put("/api/days/3/solution", {
    data: { code: "import time\n\ndef part1(data):\n    time.sleep(30)\n" },
  });
  await page.goto("/#/day/3");
  await page.getByRole("button", { name: /Run part 1/ }).click();
  await page.getByRole("button", { name: /Stop/ }).click();
  await expect(page.getByTestId("output-log")).toContainText("stopped");
  await expect(page.getByRole("button", { name: /Run part 1/ })).toBeVisible();
});

test("import examples, then run the tests", async ({ page, request }) => {
  await request.put("/api/days/1/solution", { data: { code: SUM_SOLUTION } });
  await page.goto("/#/day/1");
  await page.getByRole("tab", { name: "tests" }).click();
  await page.getByRole("button", { name: "Import examples" }).click();
  await expect(page.getByTestId("test-card")).toHaveCount(1); // the part 2 example is on the part 2 tab
  await page.getByRole("button", { name: "+ Add test" }).click();
  const second = page.getByTestId("test-card").nth(1);
  await second.locator("textarea").fill("10\n20");
  await second.locator("input").fill("31"); // wrong on purpose
  await page.getByRole("button", { name: /Run 2 tests/ }).click();
  await expect(page.getByTestId("test-card").first()).toHaveClass(/pass/);
  await expect(second).toHaveClass(/fail/);
  await expect(second).toContainText("got 30");
  await expect(page.getByTestId("output-log")).toContainText("1 of 2 tests passed");
  const saved = await (await request.get("/api/days/1/tests")).json();
  expect(saved.tests).toHaveLength(3);
});

test("submit a wrong answer, then the right one", async ({ page, request }) => {
  await request.put("/api/days/2/solution", { data: { code: SUM_SOLUTION } });
  await page.goto("/#/day/2/1");
  const answer = page.getByRole("textbox", { name: "Answer" });
  await answer.fill("1");
  await page.getByRole("button", { name: "★ Submit" }).click();
  await expect(page.getByTestId("verdict")).toContainText("too low");
  await page.getByRole("button", { name: /Run part 1/ }).click();
  const expected = await expectedSum(request, 2);
  await expect(answer).toHaveValue(expected);
  await page.getByRole("button", { name: "★ Submit" }).click();
  await expect(page.getByTestId("verdict")).toContainText("right answer");
  await expect(page.getByTestId("verdict")).toContainText("no remote");
  await expect(page.getByText(`solved: ${expected}`)).toBeVisible();
});

test("after a correct part 1, the page moves to part 2", async ({ page, request }) => {
  await request.put("/api/days/3/solution", { data: { code: SUM_SOLUTION } });
  await page.goto("/day/3"); // the URL that `elf day 3` opens
  await expect(page).toHaveURL(/#\/day\/3$/);
  await page.getByRole("button", { name: /Run part 1/ }).click();
  await expect(page.getByTestId("run-result")).toContainText(await expectedSum(request, 3));
  await page.getByRole("button", { name: "★ Submit" }).click();
  await expect(page).toHaveURL(/#\/day\/3\/2$/);
  await expect(page.getByRole("region", { name: "Puzzle" })).toContainText("sum of the squares");
  await expect(page.getByRole("tab", { name: /Part 2/ })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("textbox", { name: "Answer" })).toHaveValue("");

  await page.getByRole("button", { name: /Run part 2/ }).click();
  await expect(page.getByTestId("run-result")).toContainText("part 2 answer");
  await page.getByRole("button", { name: "★ Submit" }).click();
  await expect(page.getByTestId("verdict")).toContainText("right answer");
  await page.getByRole("link", { name: "← Calendar" }).click();
  await expect(page.getByTestId("day-3")).toHaveClass(/done/);
});

test("Ctrl+' runs and Ctrl+Enter submits", async ({ page, request }) => {
  await request.put("/api/days/1/solution", { data: { code: SUM_SOLUTION } });
  await page.goto("/#/day/1/1");
  const editor = page.getByTestId("code-editor");
  await expect(editor).toContainText("adding");
  await editor.click();
  await page.keyboard.press("Control+'");
  await expect(page.getByTestId("run-result")).toContainText(await expectedSum(request, 1));
  const before = (await (await request.get("/api/days/1/solution")).json()).code;
  await page.keyboard.press("Control+Enter");
  await expect(page.getByTestId("verdict")).toContainText("right answer");
  // Monaco did not also insert a line
  expect((await (await request.get("/api/days/1/solution")).json()).code).toBe(before);
});

test("long output stays inside the panel and the log follows the end", async ({ page, request }) => {
  await request.put("/api/days/3/solution", {
    data: { code: 'def part1(data):\n    print("\\n".join(str(1000 + i) for i in range(2000)))\n    return 1 / 0\n' },
  });
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto("/#/day/3/1");
  await page.getByRole("button", { name: /Run part 1/ }).click();
  await expect(page.getByTestId("run-result")).toContainText("ZeroDivisionError");
  const panel = (await page.locator(".output-panel").boundingBox())!;
  expect(panel.y + panel.height).toBeLessThanOrEqual(721);
  // The submit area (a form, or the "solved" note) stays visible beside a long error.
  await expect(page.locator(".submit-box")).toBeInViewport({ ratio: 1 });
  await expect(page.getByTestId("output-log").getByText("ZeroDivisionError: division by zero")).toBeInViewport();
});
