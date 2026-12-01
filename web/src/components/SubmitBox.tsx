import { useEffect, useState, type MutableRefObject } from "react";
import { api, type DayData, type SubmitResponse } from "../api";
import { dayHash } from "../route";

const PART2_DELAY_MS = 1500; // time to see the star before the page moves to part 2

interface Props {
  day: number;
  part: 1 | 2;
  data: DayData;
  answer: string | null; // the latest answer from a run of this part
  onDay: (data: DayData) => void;
  submitRef?: MutableRefObject<(() => void) | null>; // lets the Ctrl+Enter shortcut submit
}

function syncText(r: SubmitResponse): string {
  if (!r.sync) return "";
  return r.sync.pushed ? " · ☁ synced to GitHub" : ` · ${r.sync.message}`;
}

export default function SubmitBox({ day, part, data, answer, onDay, submitRef }: Props) {
  const [draft, setDraft] = useState(answer ?? "");
  const [busy, setBusy] = useState(false);
  const [verdict, setVerdict] = useState<{ ok: boolean; text: string } | null>(null);
  const [burst, setBurst] = useState(0);

  // A new run result fills the box. A new part starts with an empty box.
  useEffect(() => setDraft(answer ?? ""), [answer, part]);
  useEffect(() => setVerdict(null), [part]);

  const solved = data.solved.includes(part);

  const submit = async () => {
    const value = draft.trim();
    if (!value || busy) return;
    setBusy(true);
    setVerdict(null);
    try {
      const r = await api.submit(day, part, value);
      const ok = r.result.status === "correct";
      setVerdict({ ok, text: (ok ? "★ " : "") + r.result.message + syncText(r) });
      if (ok) setBurst((b) => b + 1);
      onDay(r.day);
      // Part 2 flow: after a correct part 1, the page moves to part 2 with no extra steps.
      if (ok && part === 1 && r.day.articles.length > 1) {
        window.setTimeout(() => (window.location.hash = dayHash(day, 2)), PART2_DELAY_MS);
      }
    } catch (e) {
      setVerdict({ ok: false, text: (e as Error).message });
    } finally {
      setBusy(false);
    }
  };

  if (submitRef) submitRef.current = solved ? null : submit;

  return (
    <div className="submit-box">
      {solved ? (
        <span className="solved-note">
          <span className="star on">★</span> solved: <code>{data.answers[String(part)]}</code>
        </span>
      ) : (
        <>
          <input
            className="answer-input"
            aria-label="Answer"
            placeholder="answer"
            value={draft}
            spellCheck={false}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && submit()}
          />
          <button className="submit" onClick={submit} disabled={busy || !draft.trim()} title="Ctrl+Enter">
            {busy ? "Sending…" : "★ Submit"}
          </button>
        </>
      )}
      {verdict && (
        <span className={`verdict ${verdict.ok ? "good" : "bad"}`} role="status" data-testid="verdict" title={verdict.text}>
          {verdict.text}
        </span>
      )}
      {burst > 0 && (
        <span key={burst} className="burst" aria-hidden="true">
          {Array.from({ length: 12 }, (_, i) => (
            <span key={i} style={{ ["--a" as string]: `${i * 30}deg` }}>★</span>
          ))}
        </span>
      )}
    </div>
  );
}
