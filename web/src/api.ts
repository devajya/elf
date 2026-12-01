// pending: unlocked, but the server has not confirmed that AoC posted the day.
export type DayState = "locked" | "pending" | "open" | "solved";

export interface CalendarDay {
  day: number;
  state: DayState;
  stars: number;
  unlocks_at: string;
}

export interface CalendarData {
  year: number;
  today: number | null;
  complete: boolean; // the event has no more days
  days: CalendarDay[];
}

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const resp = await fetch(path, {
    method,
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!resp.ok) {
    let msg = resp.statusText;
    try {
      msg = (await resp.json()).detail ?? msg;
    } catch {
      /* the body is not JSON */
    }
    throw new ApiError(resp.status, msg);
  }
  return resp.json() as Promise<T>;
}

export interface DayData {
  day: number;
  title: string;
  articles: string[];
  solved: number[];
  answers: Record<string, string>;
  url: string;
}

export interface SyncResult {
  committed: boolean;
  pushed: boolean;
  message: string;
}

export interface SubmitResponse {
  result: { status: "correct" | "wrong" | "blocked" | "already_solved"; message: string };
  sync: SyncResult | null;
  day: DayData;
}

export interface TestCaseData {
  part: 1 | 2;
  input: string;
  expected: string;
}

export const api = {
  calendar: () => request<CalendarData>("GET", "/api/calendar"),
  day: (day: number) => request<DayData>("GET", `/api/days/${day}`),
  input: (day: number) => request<{ input: string }>("GET", `/api/days/${day}/input`).then((r) => r.input),
  refresh: (day: number) => request<DayData & { sync: SyncResult | null }>("POST", `/api/days/${day}/refresh`),
  submit: (day: number, part: 1 | 2, answer: string) =>
    request<SubmitResponse>("POST", `/api/days/${day}/submit`, { part, answer }),
  solution: (day: number) => request<{ code: string; path: string }>("GET", `/api/days/${day}/solution`),
  saveSolution: (day: number, code: string) => request<{ ok: boolean }>("PUT", `/api/days/${day}/solution`, { code }),
  tests: (day: number) => request<{ tests: TestCaseData[] }>("GET", `/api/days/${day}/tests`).then((r) => r.tests),
  saveTests: (day: number, tests: TestCaseData[]) => request<{ tests: TestCaseData[] }>("PUT", `/api/days/${day}/tests`, { tests }),
  importExamples: (day: number) =>
    request<{ tests: TestCaseData[]; added: number; found: number }>("POST", `/api/days/${day}/tests/import`),
};
