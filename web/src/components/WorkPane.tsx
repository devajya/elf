import { lazy, Suspense, useEffect, useRef, useState } from "react";
import type { DayData } from "../api";
import { dayHash } from "../route";
import { useSolution, type SaveStatus } from "../useSolution";
import InputView from "./InputView";
import OutputLog, { ResultLine } from "./OutputPanel";
import { useRun } from "../useRun";
import { useTests } from "../useTests";
import TestsPanel from "./TestsPanel";
import SubmitBox from "./SubmitBox";

// Monaco is large. Load it only on the day page.
const CodeEditor = lazy(() => import("./CodeEditor"));

type Tab = "code" | "tests" | "input";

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
  onDay: (data: DayData) => void;
}

export default function WorkPane({ day, part, data, onDay }: Props) {
  const [tab, setTab] = useState<Tab>("code");
  const solution = useSolution(day);
  const run = useRun();
  const tests = useTests(day);

  const startRun = async () => {
    if (run.running) return;
    await solution.flush();
    run.start(day, part, "input");
  };

  // Window shortcuts: Ctrl+' runs, Ctrl+Enter submits. The capture phase sees the keys
  // before Monaco, so Monaco does not also act on Ctrl+Enter ("insert line below").
  const submitRef = useRef<(() => void) | null>(null);
  const runRef = useRef(startRun);
  runRef.current = startRun;
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey) return;
      if (e.key === "'" || e.code === "Quote") {
        e.preventDefault();
        e.stopPropagation();
        void runRef.current();
      } else if (e.key === "Enter") {
        e.preventDefault();
        e.stopPropagation();
        submitRef.current?.();
      }
    };
    window.addEventListener("keydown", onKey, { capture: true });
    return () => window.removeEventListener("keydown", onKey, { capture: true });
  }, []);

  const startTests = async () => {
    if (run.running) return;
    await Promise.all([solution.flush(), tests.flush()]);
    run.start(day, part, "tests");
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
        <button role="tab" aria-selected={tab === "tests"} className={`tab ${tab === "tests" ? "active" : ""}`} onClick={() => setTab("tests")}>
          tests
        </button>
        <button role="tab" aria-selected={tab === "input"} className={`tab ${tab === "input" ? "active" : ""}`} onClick={() => setTab("input")}>
          input.txt
        </button>
      </div>
      <div className="tab-body">
        <div className="tab-panel" hidden={tab !== "code"} title={solution.path}>
          {solution.initial !== null && (
            <Suspense fallback={<p className="pad muted">Loading the editor…</p>}>
              <CodeEditor value={solution.initial} onChange={solution.change} onSave={solution.flush} />
            </Suspense>
          )}
        </div>
        <div className="tab-panel scroll" hidden={tab !== "tests"}>
          <TestsPanel part={part} state={tests} outcomes={run.tests} running={run.running} onRun={startTests} />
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
            <button className="run" onClick={startRun} title="Ctrl+'">
              ▶ Run part {part}
            </button>
          )}
          {run.running && <span className="spinner" aria-label="running" />}
          {run.result && <ResultLine result={run.result} />}
          <span className="spacer" />
          <SubmitBox day={day} part={part} data={data} answer={run.result?.part === part ? run.result.answer : null} onDay={onDay} submitRef={submitRef} />
        </div>
        <OutputLog chunks={run.chunks} truncated={!!run.result?.truncated} />
      </div>
    </section>
  );
}
