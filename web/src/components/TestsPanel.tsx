import type { TestCaseData } from "../api";
import type { TestOutcome } from "../useRun";
import type { useTests } from "../useTests";

interface Props {
  part: 1 | 2;
  state: ReturnType<typeof useTests>;
  outcomes: TestOutcome[] | null;
  running: boolean;
  onRun: () => void;
}

export default function TestsPanel({ part, state, outcomes, running, onRun }: Props) {
  const { tests, update, importExamples, message } = state;
  if (!tests) return <p className="pad muted">Loading tests…</p>;

  // Keep the position in the full list, so edits change the correct test.
  const mine = tests.map((t, i) => ({ t, i })).filter(({ t }) => t.part === part);
  const change = (i: number, patch: Partial<TestCaseData>) => update(tests.map((t, j) => (j === i ? { ...t, ...patch } : t)));
  const remove = (i: number) => update(tests.filter((_, j) => j !== i));
  const add = () => update([...tests, { part, input: "", expected: "" }]);

  return (
    <div className="tests-panel">
      <div className="tests-bar">
        <button className="ghost" onClick={add}>
          + Add test
        </button>
        <button className="ghost" onClick={importExamples} title="Read the examples from the cached puzzle text">
          Import examples
        </button>
        <span className="spacer" />
        {message && <span className="muted small-text">{message}</span>}
        <button className="run" onClick={onRun} disabled={running || mine.length === 0}>
          ✓ Run {mine.length} test{mine.length === 1 ? "" : "s"}
        </button>
      </div>
      {mine.length === 0 && (
        <p className="pad muted">
          No tests for part {part}. Tests are optional. Add an example input and the answer that you expect.
        </p>
      )}
      <ol className="tests-list">
        {mine.map(({ t, i }, n) => {
          const o = outcomes?.find((x) => x.index === n + 1);
          return (
            <li key={i} className={`test-card ${o ? (o.passed ? "pass" : "fail") : ""}`} data-testid="test-card">
              <div className="test-head">
                <span className="test-name">Test {n + 1}</span>
                {o && (
                  <span className={o.passed ? "badge pass" : "badge fail"}>
                    {o.passed ? "✓ pass" : o.error ? `✗ ${o.error}` : `✗ got ${o.actual ?? "None"}`}
                  </span>
                )}
                <span className="spacer" />
                <button className="ghost small" onClick={() => remove(i)} aria-label={`Delete test ${n + 1}`}>
                  Delete
                </button>
              </div>
              <textarea
                className="test-input"
                value={t.input}
                placeholder="example input"
                spellCheck={false}
                rows={Math.min(10, Math.max(3, t.input.split("\n").length))}
                onChange={(e) => change(i, { input: e.target.value })}
              />
              <label className="test-expected">
                expected
                <input value={t.expected} spellCheck={false} onChange={(e) => change(i, { expected: e.target.value })} />
              </label>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
