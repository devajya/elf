import { useEffect, useRef } from "react";
import type { DayData } from "../api";
import { cleanPuzzleHtml } from "../puzzleHtml";

export default function PuzzlePane({ data, part }: { data: DayData; part: 1 | 2 }) {
  const ref = useRef<HTMLElement>(null);

  // Scroll to the part that is selected.
  useEffect(() => {
    const el = ref.current?.querySelectorAll("article")[part - 1];
    el?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [part, data.articles.length]);

  return (
    <section className="puzzle" ref={ref} aria-label="Puzzle">
      {data.articles.map((html, i) => (
        <article key={i} className="day-desc" dangerouslySetInnerHTML={{ __html: cleanPuzzleHtml(html) }} />
      ))}
      {data.solved.map((p) => (
        <p key={p} className="answer-note">
          Part {p} answer: <code>{data.answers[String(p)]}</code>
        </p>
      ))}
      {data.articles.length < 2 && !data.solved.includes(1) && (
        <p className="locked-note">❄ Part 2 unlocks when part 1 is correct.</p>
      )}
    </section>
  );
}
