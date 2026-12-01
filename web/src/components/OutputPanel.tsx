import { useEffect, useRef } from "react";
import type { Chunk, RunResult } from "../useRun";

function formatSeconds(s: number): string {
  if (s < 0.001) return `${(s * 1e6).toFixed(0)} µs`;
  if (s < 1) return `${(s * 1000).toFixed(1)} ms`;
  return `${s.toFixed(2)} s`;
}

export function ResultLine({ result }: { result: RunResult & { part: number } }) {
  if (result.error)
    return (
      <span className="result bad" data-testid="run-result" title={result.error}>
        ✗ {result.error}
      </span>
    );
  if (result.answer === null)
    return (
      <span className="result muted" data-testid="run-result">
        part{result.part}() returned None
      </span>
    );
  return (
    <span className="result good" data-testid="run-result">
      <span className="label">part {result.part} answer</span>
      <code className="answer">{result.answer}</code>
      {result.seconds !== null && <span className="muted">{formatSeconds(result.seconds)}</span>}
      <button className="ghost small" onClick={() => navigator.clipboard.writeText(result.answer!)}>
        Copy
      </button>
    </span>
  );
}

export default function OutputLog({ chunks, truncated }: { chunks: Chunk[]; truncated: boolean }) {
  const ref = useRef<HTMLPreElement>(null);
  // Follow the end of the output (for example, a traceback), unless the user scrolled up.
  // Measure on scroll, before new output arrives: a large chunk is far from the end after render.
  const follow = useRef(true);
  useEffect(() => {
    const el = ref.current;
    if (chunks.length === 0) follow.current = true; // a new run
    if (el && follow.current) el.scrollTop = el.scrollHeight;
  }, [chunks]);
  const onScroll = () => {
    const el = ref.current!;
    follow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40;
  };
  return (
    <pre className="output-log" ref={ref} data-testid="output-log" onScroll={onScroll}>
      {chunks.length === 0 && <span className="muted">Press Run (Ctrl+') to run your code on your input. Ctrl+Enter submits the answer.</span>}
      {chunks.map((c, i) => (
        <span key={i} className={c.stream}>
          {c.text}
        </span>
      ))}
      {truncated && <span className="info">… output truncated</span>}
    </pre>
  );
}
