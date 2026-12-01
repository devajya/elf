// Hash routes: "#/" is the calendar, "#/day/3" and "#/day/3/2" open a day and part.
export type Route = { page: "calendar" } | { page: "day"; day: number; part: 1 | 2 | null };

export function parseHash(hash: string): Route {
  const m = hash.match(/^#\/day\/(\d{1,2})(?:\/([12]))?\/?$/);
  if (!m) return { page: "calendar" };
  return { page: "day", day: Number(m[1]), part: m[2] ? (Number(m[2]) as 1 | 2) : null };
}

export function dayHash(day: number, part?: 1 | 2): string {
  return part ? `#/day/${day}/${part}` : `#/day/${day}`;
}
