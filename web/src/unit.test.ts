import { describe, expect, it } from "vitest";
import { dayHash, parseHash } from "./route";
import { formatCountdown } from "./time";
import { absoluteAocUrl } from "./puzzleHtml";
import { columns } from "./components/Calendar";

describe("parseHash", () => {
  it("gives the calendar for empty or unknown hashes", () => {
    expect(parseHash("")).toEqual({ page: "calendar" });
    expect(parseHash("#/nope")).toEqual({ page: "calendar" });
    expect(parseHash("#/day/3/9")).toEqual({ page: "calendar" });
  });
  it("reads the day and the part", () => {
    expect(parseHash("#/day/3")).toEqual({ page: "day", day: 3, part: null });
    expect(parseHash("#/day/12/2")).toEqual({ page: "day", day: 12, part: 2 });
  });
  it("is the inverse of dayHash", () => {
    expect(parseHash(dayHash(7, 1))).toEqual({ page: "day", day: 7, part: 1 });
  });
});

describe("formatCountdown", () => {
  it("formats durations", () => {
    expect(formatCountdown(0)).toBe("now");
    expect(formatCountdown(65_000)).toBe("1m 5s");
    expect(formatCountdown(3 * 3600_000 + 120_000)).toBe("3h 2m");
    expect(formatCountdown(2 * 86400_000 + 3600_000)).toBe("2d 1h");
  });
});

describe("absoluteAocUrl", () => {
  it("makes AoC links absolute and keeps anchors", () => {
    expect(absoluteAocUrl("/2026/day/1/input")).toBe("https://adventofcode.com/2026/day/1/input");
    expect(absoluteAocUrl("https://example.com/x")).toBe("https://example.com/x");
    expect(absoluteAocUrl("#part2")).toBe("#part2");
  });
});

describe("columns", () => {
  it("grows the calendar grid with the number of days", () => {
    expect([1, 2, 4, 5, 9, 10, 13, 16, 17, 25].map(columns)).toEqual([1, 2, 2, 3, 3, 4, 4, 4, 5, 5]);
  });
});
