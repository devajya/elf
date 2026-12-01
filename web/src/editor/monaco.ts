// Load Monaco from the npm package (not from a CDN), with Python support only.
import "monaco-editor/esm/vs/editor/editor.all.js";
import "monaco-editor/esm/vs/basic-languages/python/python.contribution";
import * as monaco from "monaco-editor/esm/vs/editor/editor.api";
import EditorWorker from "monaco-editor/esm/vs/editor/editor.worker?worker";
import { defineElfTheme } from "./theme";

self.MonacoEnvironment = { getWorker: () => new EditorWorker() };
defineElfTheme(monaco);

export { monaco };
