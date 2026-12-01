import { useEffect, useRef } from "react";
import { monaco } from "../editor/monaco";
import { EDITOR_OPTIONS } from "../editor/theme";

interface Props {
  value: string;
  onChange: (code: string) => void;
  onSave: () => void;
}

// Monaco keeps its own state. `value` sets the first text only, so the cursor does not move while you type.
// Ctrl+' (run) and Ctrl+Enter (submit) are window shortcuts in WorkPane, so they also work outside the editor.
export default function CodeEditor({ value, onChange, onSave }: Props) {
  const host = useRef<HTMLDivElement>(null);
  const handlers = useRef({ onChange, onSave });
  handlers.current = { onChange, onSave };

  useEffect(() => {
    const editor = monaco.editor.create(host.current!, { ...EDITOR_OPTIONS, value });
    editor.onDidChangeModelContent(() => handlers.current.onChange(editor.getValue()));
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => handlers.current.onSave());
    editor.focus();
    return () => editor.dispose();
    // The editor is created one time for each mount. The parent remounts it for a new day.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return <div ref={host} className="code-editor" data-testid="code-editor" />;
}
