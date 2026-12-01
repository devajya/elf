import { useCallback, useEffect, useState } from "react";
import { api, ApiError, type DayData } from "../api";
import PuzzlePane from "./PuzzlePane";
import WorkPane from "./WorkPane";

function defaultPart(data: DayData): 1 | 2 {
  return data.solved.includes(1) && data.articles.length > 1 ? 2 : 1;
}

export default function DayView({ day, part: routePart }: { day: number; part: 1 | 2 | null }) {
  const [data, setData] = useState<DayData | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    api.day(day).then(setData, setError);
  }, [day]);

  useEffect(load, [load]);

  const checkAoc = async () => {
    try {
      const fresh = await api.refresh(day);
      const gained = fresh.solved.length - (data?.solved.length ?? 0);
      setData(fresh);
      const synced = fresh.sync ? ` ${fresh.sync.pushed ? "Synced to GitHub." : fresh.sync.message}` : "";
      setNotice(gained > 0 ? `AoC shows a new star!${synced}` : "AoC shows no new stars.");
    } catch (e) {
      setNotice((e as Error).message);
    }
  };

  if (error)
    return (
      <div className="center">
        <p className="error">{error.message}</p>
        {error.status === 401 && (
          <p>
            In a terminal, run <code>elf login</code>, then reload this page.
          </p>
        )}
        <a href="#/">← Calendar</a>
      </div>
    );
  if (!data) return <p className="center">Unwrapping day {day}…</p>;

  const part = routePart && (routePart === 1 || data.articles.length > 1) ? routePart : defaultPart(data);

  return (
    <div className="day-page">
      <nav className="topbar">
        <a href="#/" className="back">
          ← Calendar
        </a>
        <h1>
          Day {day}: <span className="puzzle-title">{data.title}</span>
        </h1>
        <span className="stars">
          <span className={data.solved.includes(1) ? "star on" : "star"}>★</span>
          <span className={data.solved.includes(2) ? "star on" : "star"}>★</span>
        </span>
        <span className="spacer" />
        {notice && (
          <span className="notice" role="status" onAnimationEnd={() => setNotice(null)}>
            {notice}
          </span>
        )}
        <button className="ghost" onClick={checkAoc} title="Find parts that you solved on adventofcode.com">
          Check AoC
        </button>
        <a className="ghost button" href={data.url} target="_blank" rel="noopener noreferrer">
          AoC ↗
        </a>
      </nav>
      <div className="split">
        <PuzzlePane data={data} part={part} />
        <WorkPane day={day} part={part} data={data} onDay={setData} />
      </div>
    </div>
  );
}
