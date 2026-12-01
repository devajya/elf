import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";

export type SaveStatus = "loading" | "saved" | "unsaved" | "saving" | "error";

const AUTOSAVE_MS = 700;

// Load solution.py for a day and save it automatically after each change.
export function useSolution(day: number) {
  const [initial, setInitial] = useState<string | null>(null);
  const [path, setPath] = useState("");
  const [status, setStatus] = useState<SaveStatus>("loading");
  const code = useRef("");
  const dirty = useRef(false);
  const timer = useRef<number | undefined>(undefined);
  const pending = useRef<Promise<void> | null>(null);

  useEffect(() => {
    api.solution(day).then(
      (s) => {
        code.current = s.code;
        setInitial(s.code);
        setPath(s.path);
        setStatus("saved");
      },
      () => setStatus("error"),
    );
    // Warn before the tab closes with changes that are not saved.
    const beforeUnload = (e: BeforeUnloadEvent) => {
      if (dirty.current) e.preventDefault();
    };
    window.addEventListener("beforeunload", beforeUnload);
    return () => {
      window.removeEventListener("beforeunload", beforeUnload);
      window.clearTimeout(timer.current);
      // Save the last change when you leave the day before the autosave runs.
      if (dirty.current) void api.saveSolution(day, code.current);
    };
  }, [day]);

  const flush = useCallback(async () => {
    window.clearTimeout(timer.current);
    if (pending.current) await pending.current;
    dirty.current = false;
    setStatus("saving");
    const p = api.saveSolution(day, code.current).then(
      () => setStatus((s) => (s === "saving" ? "saved" : s)),
      () => {
        dirty.current = true;
        setStatus("error");
      },
    );
    pending.current = p;
    await p;
    pending.current = null;
  }, [day]);

  const change = useCallback(
    (next: string) => {
      code.current = next;
      dirty.current = true;
      setStatus("unsaved");
      window.clearTimeout(timer.current);
      timer.current = window.setTimeout(flush, AUTOSAVE_MS);
    },
    [flush],
  );

  return { initial, path, status, change, flush };
}
