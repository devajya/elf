// The look and feel of the code area. Change the colors and options here.
import type * as Monaco from "monaco-editor/esm/vs/editor/editor.api";

export const THEME = "elf-night";

const c = {
  bg: "#0a1222",
  fg: "#e8eef8",
  holly: "#ff6b7a",
  pine: "#6fdc9f",
  gold: "#f2c14e",
  ice: "#8fd3ff",
  frost: "#c9b8ff",
  comment: "#6f84a8",
  lineHi: "#111d35",
  select: "#24426e",
  gutter: "#3d5277",
};

export function defineElfTheme(monaco: typeof Monaco) {
  monaco.editor.defineTheme(THEME, {
    base: "vs-dark",
    inherit: true,
    rules: [
      { token: "", foreground: c.fg.slice(1) },
      { token: "keyword", foreground: c.holly.slice(1), fontStyle: "bold" },
      { token: "string", foreground: c.pine.slice(1) },
      { token: "string.escape", foreground: c.ice.slice(1) },
      { token: "number", foreground: c.gold.slice(1) },
      { token: "comment", foreground: c.comment.slice(1), fontStyle: "italic" },
      { token: "delimiter", foreground: "a9b8d4" },
      { token: "tag", foreground: c.frost.slice(1) }, // decorators
      { token: "type", foreground: c.ice.slice(1) },
    ],
    colors: {
      "editor.background": c.bg,
      "editor.foreground": c.fg,
      "editorCursor.foreground": c.gold,
      "editor.lineHighlightBackground": c.lineHi,
      "editor.selectionBackground": c.select,
      "editorLineNumber.foreground": c.gutter,
      "editorLineNumber.activeForeground": c.gold,
      "editorIndentGuide.background1": "#16243f",
      "editorIndentGuide.activeBackground1": "#2b4470",
      "editorBracketMatch.background": "#2f9e6b33",
      "editorBracketMatch.border": c.pine,
      "editorWidget.background": "#0f1a30",
      "scrollbarSlider.background": "#22345a88",
    },
  });
}

export const EDITOR_OPTIONS: Monaco.editor.IStandaloneEditorConstructionOptions = {
  theme: THEME,
  language: "python",
  fontFamily: '"JetBrains Mono", "Fira Code", "Cascadia Code", Consolas, monospace',
  fontSize: 14,
  lineHeight: 22,
  tabSize: 4,
  insertSpaces: true,
  minimap: { enabled: false },
  scrollBeyondLastLine: false,
  smoothScrolling: true,
  cursorBlinking: "phase",
  cursorSmoothCaretAnimation: "on",
  renderLineHighlight: "all",
  padding: { top: 12 },
  automaticLayout: true,
};
