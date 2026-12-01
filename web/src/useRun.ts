import { useCallback, useEffect, useRef, useState } from "react";

export type Stream = "stdout" | "stderr" | "info";
export interface Chunk {
  stream: Stream;
  text: string;
}

export interface RunResult {
  answer: string | null;
  seconds: number | null;
  error: string | null;
  exit_code: number | null;
  timed_out: boolean;
  truncated: boolean;
}

export interface TestOutcome {
  index: number;
  passed: boolean;
  expected: string;
  actual: string | null;
  error: string | null;
}

export type RunMode = "input" | "tests";

const MAX_CHARS = 200_000; // keep the end of very long output only

function append(chunks: Chunk[], stream: Stream, text: string): Chunk[] {
  const next = chunks.slice();
  const last = next[next.length - 1];
  if (last && last.stream === stream) next[next.length - 1] = { stream, text: last.text + text };
  else next.push({ stream, text });
  let total = next.reduce((n, c) => n + c.text.length, 0);
  while (total > MAX_CHARS && next.length > 1) total -= next.shift()!.text.length;
  if (total > MAX_CHARS) next[0] = { ...next[0], text: next[0].text.slice(total - MAX_CHARS) };
  return next;
}

// One WebSocket for each run. The server streams output, then the result.
export function useRun() {
  const [running, setRunning] = useState(false);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [result, setResult] = useState<(RunResult & { part: number }) | null>(null);
  const [tests, setTests] = useState<TestOutcome[] | null>(null);
  const ws = useRef<WebSocket | null>(null);

  useEffect(() => () => ws.current?.close(), []);

  const start = useCallback((day: number, part: 1 | 2, mode: RunMode) => {
    ws.current?.close();
    setRunning(true);
    setChunks([]);
    setResult(null);
    setTests(mode === "tests" ? [] : null);
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const sock = new WebSocket(`${proto}://${location.host}/api/run`);
    ws.current = sock;
    const info = (text: string) => setChunks((c) => append(c, "info", text));
    sock.onopen = () => sock.send(JSON.stringify({ action: "run", day, part, mode }));
    sock.onmessage = (ev) => {
      const e = JSON.parse(ev.data);
      if (e.type === "start") info(`❄ running ${e.label}\n`);
      else if (e.type === "output") setChunks((c) => append(c, e.stream, e.data));
      else if (e.type === "result") setResult({ ...e, part });
      else if (e.type === "test") {
        setTests((t) => [...(t ?? []), e as TestOutcome]);
        info(e.passed ? `✓ test ${e.index} passed\n` : `✗ test ${e.index}: expected ${e.expected}, got ${e.error ?? e.actual}\n`);
      } else if (e.type === "tests_done") info(`${e.passed === e.total ? "★" : "✗"} ${e.passed} of ${e.total} tests passed\n`);
      else if (e.type === "error") info(`✗ ${e.detail}\n`);
      else if (e.type === "done") {
        if (e.stopped) info("■ stopped\n");
        setRunning(false);
        sock.close();
      }
    };
    sock.onerror = () => info("✗ lost the connection to the elf server\n");
    sock.onclose = () => {
      if (ws.current === sock) setRunning(false);
    };
  }, []);

  const stop = useCallback(() => {
    ws.current?.send(JSON.stringify({ action: "stop" }));
  }, []);

  return { running, chunks, result, tests, start, stop };
}
