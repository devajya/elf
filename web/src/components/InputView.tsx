import { useEffect, useState } from "react";
import { api } from "../api";

export default function InputView({ day }: { day: number }) {
  const [text, setText] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.input(day).then(setText, (e: Error) => setError(e.message));
  }, [day]);

  if (error) return <p className="error pad">{error}</p>;
  if (text === null) return <p className="pad muted">Loading input…</p>;
  const lines = text.split("\n");
  return (
    <div className="input-view">
      <div className="input-meta">
        {lines.length} lines · {text.length} chars
        <button className="ghost small" onClick={() => navigator.clipboard.writeText(text)}>
          Copy
        </button>
      </div>
      <pre data-testid="input-text">{text}</pre>
    </div>
  );
}
