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

function DayTile({ d, today, now }: { d: CalendarDay; today: boolean; now: number }) {
  const unlockMs = new Date(d.unlocks_at).getTime();
  const locked = d.state === "locked" && unlockMs > now;
  const cls = `tile ${locked ? "locked" : "open"} ${today ? "today" : ""} ${d.stars === 2 ? "done" : ""}`;
  const body = (
    <>
      <span className="ribbon" aria-hidden="true" />
      <span className="num">{d.day}</span>
      {locked ? <span className="countdown">{formatCountdown(unlockMs - now)}</span> : <Stars n={d.stars} />}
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

  // Get the calendar again when a locked day passes its unlock time.
  const nextUnlock = data?.days.find((d) => d.state === "locked")?.unlocks_at;
  useEffect(() => {
    if (nextUnlock && new Date(nextUnlock).getTime() <= now) api.calendar().then(setData, () => {});
  }, [nextUnlock, now]);

  if (error) return <p className="center error">Cannot load the calendar: {error}</p>;
  if (!data) return <p className="center">Waking the elves…</p>;
  const stars = data.days.reduce((n, d) => n + d.stars, 0);
  return (
    <main className="calendar-page">
      <header className="title">
        <h1>
          Advent of Code <span className="year">{data.year}</span>
        </h1>
        <p className="subtitle">
          <span className="star on">★</span> {stars} / {data.days.length * 2}
        </p>
      </header>
      <section className="calendar" aria-label="Calendar" style={{ ["--cols" as string]: data.days.length > 12 ? 5 : 4 }}>
        {data.days.map((d) => (
          <DayTile key={d.day} d={d} today={d.day === data.today} now={now} />
        ))}
      </section>
    </main>
  );
}
