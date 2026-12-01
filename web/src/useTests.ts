import { useCallback, useEffect, useRef, useState } from "react";
import { api, type TestCaseData } from "./api";

const SAVE_MS = 500;

// Load tests.toml for a day and save it after each change.
export function useTests(day: number) {
  const [tests, setTests] = useState<TestCaseData[] | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const latest = useRef<TestCaseData[]>([]);
  const timer = useRef<number | undefined>(undefined);
  const dirty = useRef(false);

  useEffect(() => {
    api.tests(day).then((t) => {
      latest.current = t;
      setTests(t);
    });
    return () => {
      window.clearTimeout(timer.current);
      if (dirty.current) void api.saveTests(day, latest.current);
    };
  }, [day]);

  const flush = useCallback(async () => {
    window.clearTimeout(timer.current);
    if (!dirty.current) return;
    dirty.current = false;
    await api.saveTests(day, latest.current);
  }, [day]);

  const update = useCallback(
    (next: TestCaseData[]) => {
      latest.current = next;
      dirty.current = true;
      setTests(next);
      window.clearTimeout(timer.current);
      timer.current = window.setTimeout(flush, SAVE_MS);
    },
    [flush],
  );

  const importExamples = useCallback(async () => {
    await flush();
    try {
      const r = await api.importExamples(day);
      latest.current = r.tests;
      setTests(r.tests);
      setMessage(r.found === 0 ? "No examples found in the puzzle text." : `Added ${r.added} of ${r.found} examples.`);
    } catch (e) {
      setMessage((e as Error).message);
    }
  }, [day, flush]);

  return { tests, update, flush, importExamples, message };
}
