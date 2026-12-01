import { useEffect, useState } from "react";
import { api, type CalendarData, type CalendarDay } from "../api";
import { dayHash } from "../route";
import { formatCountdown } from "../time";

function useNow(ms: number): number {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), ms);
    return () => clearInterval(id);
  }, [ms]);
  return now;
}

function Stars({ n }: { n: number }) {
  return (
    <span className="stars" aria-label={`${n} of 2 stars`}>
      <span className={n >= 1 ? "star on" : "star"}>★</span>
      <span className={n >= 2 ? "star on" : "star"}>★</span>
    </span>
  );
}

// Columns for n tiles: a square grid, with 1 to 5 columns.
export function columns(n: number): number {
  return Math.min(5, Math.max(1, Math.ceil(Math.sqrt(n))));
}

function DayTile({ d, today, now }: { d: CalendarDay; today: boolean; now: number }) {
  const unlockMs = new Date(d.unlocks_at).getTime();
  const locked = d.state === "locked" || d.state === "pending";
  const cls = `tile ${locked ? "locked" : "open"} ${today ? "today" : ""} ${d.stars === 2 ? "done" : ""}`;
  const status = unlockMs > now ? formatCountdown(unlockMs - now) : "checking…";
  const body = (
    <>
      <span className="ribbon" aria-hidden="true" />
      <span className="num">{d.day}</span>
      {locked ? <span className="countdown">{status}</span> : <Stars n={d.stars} />}
    </>
  );
  return locked ? (
    <div className={cls} data-testid={`day-${d.day}`}>
      {body}
    </div>
  ) : (
    <a className={cls} href={dayHash(d.day)} data-testid={`day-${d.day}`}>
      {body}
    </a>
  );
}

export default function Calendar() {
  const [data, setData] = useState<CalendarData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const now = useNow(1000);

  useEffect(() => {
    api.calendar().then(setData, (e: Error) => setError(e.message));
  }, []);

  // When the next day passes its unlock time, ask the server again (a few seconds later,
  // then each 30 s until the server confirms it). The server limits its requests to AoC.
  const next = data?.days.find((d) => d.state === "locked" || d.state === "pending");
  const due = next ? new Date(next.unlocks_at).getTime() + 3000 : null;
  const [lastAsk, setLastAsk] = useState(0);
  useEffect(() => {
    if (due !== null && now >= due && now - lastAsk >= 30_000) {
      setLastAsk(now);
      api.calendar().then(setData, () => {});
    }
  }, [due, now, lastAsk]);

  if (error) return <p className="center error">Cannot load the calendar: {error}</p>;
  if (!data) return <p className="center">Waking the elves…</p>;
  const stars = data.days.reduce((n, d) => n + d.stars, 0);
  const posted = data.days.filter((d) => d.state === "open" || d.state === "solved").length;
  return (
    <main className="calendar-page">
      <header className="title">
        <h1>
          Advent of Code <span className="year">{data.year}</span>
        </h1>
        <p className="subtitle">
          <span className="star on">★</span> {stars} / {posted * 2}
          {data.complete && <span className="muted"> · the event is complete</span>}
        </p>
      </header>
      <section className="calendar" aria-label="Calendar" style={{ ["--cols" as string]: columns(data.days.length) }}>
        {data.days.map((d) => (
          <DayTile key={d.day} d={d} today={d.day === data.today} now={now} />
        ))}
      </section>
    </main>
  );
}
