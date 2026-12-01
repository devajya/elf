import DOMPurify from "dompurify";

const AOC = "https://adventofcode.com";

// Puzzle links are relative to adventofcode.com. Make them absolute.
export function absoluteAocUrl(href: string): string {
  if (href.startsWith("#")) return href;
  try {
    return new URL(href, `${AOC}/`).href;
  } catch {
    return AOC;
  }
}

let hooked = false;

export function cleanPuzzleHtml(html: string): string {
  if (!hooked) {
    DOMPurify.addHook("afterSanitizeAttributes", (node) => {
      if (node.tagName === "A" && node.getAttribute("href")) {
        const href = absoluteAocUrl(node.getAttribute("href")!);
        node.setAttribute("href", href);
        if (!href.startsWith("#")) {
          node.setAttribute("target", "_blank");
          node.setAttribute("rel", "noopener noreferrer");
        }
      }
    });
    hooked = true;
  }
  return DOMPurify.sanitize(html, { ADD_ATTR: ["target"] });
}
