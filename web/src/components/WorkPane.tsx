import { lazy, Suspense, useState } from "react";
import type { DayData } from "../api";
import { dayHash } from "../route";
import { useSolution, type SaveStatus } from "../useSolution";
import InputView from "./InputView";
import OutputLog, { ResultLine } from "./OutputPanel";
import { useRun } from "../useRun";

// Monaco is large. Load it only on the day page.
const CodeEditor = lazy(() => import("./CodeEditor"));

type Tab = "code" | "input";

const STATUS_TEXT: Record<SaveStatus, string> = {
  loading: "loading…",
  saved: "saved",
  unsaved: "●",
  saving: "saving…",
  error: "save failed",
};

interface Props {
  day: number;
  part: 1 | 2;
  data: DayData;
}

export default function WorkPane({ day, part, data }: Props) {
  const [tab, setTab] = useState<Tab>("code");
  const solution = useSolution(day);
  const run = useRun();

  const startRun = async () => {
    if (run.running) return;
    await solution.flush();
    run.start(day, part, "input");
  };
  const part2Open = data.articles.length > 1;

  return (
    <section className="work">
      <div className="tabs" role="tablist">
        <div className="part-switch">
          {([1, 2] as const).map((p) => (
            <a
              key={p}
              role="tab"
              aria-selected={part === p}
              className={`part ${part === p ? "active" : ""} ${p === 2 && !part2Open ? "disabled" : ""}`}
              href={p === 2 && !part2Open ? undefined : dayHash(day, p)}
            >
              Part {p}
              {data.solved.includes(p) && <span className="star on"> ★</span>}
            </a>
          ))}
        </div>
        <span className="spacer" />
        <button role="tab" aria-selected={tab === "code"} className={`tab ${tab === "code" ? "active" : ""}`} onClick={() => setTab("code")}>
          solution.py <span className={`save-status ${solution.status}`}>{STATUS_TEXT[solution.status]}</span>
        </button>
        <button role="tab" aria-selected={tab === "input"} className={`tab ${tab === "input" ? "active" : ""}`} onClick={() => setTab("input")}>
          input.txt
        </button>
      </div>
      <div className="tab-body">
        <div className="tab-panel" hidden={tab !== "code"} title={solution.path}>
          {solution.initial !== null && (
            <Suspense fallback={<p className="pad muted">Loading the editor…</p>}>
              <CodeEditor value={solution.initial} onChange={solution.change} onSave={solution.flush} onRun={startRun} />
            </Suspense>
          )}
        </div>
        <div className="tab-panel" hidden={tab !== "input"}>
          {tab === "input" && <InputView day={day} />}
        </div>
      </div>
      <div className="output-panel">
        <div className="output-bar">
          {run.running ? (
            <button className="stop" onClick={run.stop}>
              ■ Stop
            </button>
          ) : (
            <button className="run" onClick={startRun} title="Ctrl+Enter">
              ▶ Run part {part}
            </button>
          )}
          {run.running && <span className="spinner" aria-label="running" />}
          {run.result && <ResultLine result={run.result} />}
        </div>
        <OutputLog chunks={run.chunks} truncated={!!run.result?.truncated} />
      </div>
    </section>
  );
}
