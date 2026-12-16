import { render, screen, within } from "@testing-library/react";
import { expect, test } from "vitest";
import { MarkdownText } from "@/shared/ui/MarkdownText";

function renderMarkdown(text: string): HTMLElement {
  return render(<MarkdownText>{text}</MarkdownText>).container;
}

function codeBlock(language: string, code: string): string {
  return `Look:\n\n\`\`\`${language}\n${code}\n\`\`\`\n`;
}

test("shows bold text, lists and inline code", () => {
  renderMarkdown("This is **NOT** it:\n\n- one\n- `two`");

  expect(screen.getByText("NOT").tagName).toBe("STRONG");
  const items = within(screen.getByRole("list")).getAllByRole("listitem");
  expect(items.map((item) => item.textContent)).toEqual(["one", "two"]);
  expect(screen.getByText("two").tagName).toBe("CODE");
});

const PYTHON = 'def greet(name):\n    if name:\n        return "hi"';

test.each(["python", "py"])("colors a %s block, text unchanged", (language) => {
  const container = renderMarkdown(codeBlock(language, PYTHON));

  expect(container.querySelector("pre .hljs-keyword")).toHaveTextContent("def");
  expect(container.querySelector("pre")?.textContent).toBe(`${PYTHON}\n`);
});

test.each([
  ["no language", ""],
  ["an unknown language", "klingon"],
])("shows a block with %s without colors", (_name, language) => {
  const container = renderMarkdown(codeBlock(language, PYTHON));

  expect(container.querySelector("pre")?.textContent).toBe(`${PYTHON}\n`);
  expect(container.querySelector("pre span")).toBeNull();
});

test("shows raw HTML as text", () => {
  const container = renderMarkdown("Use <tool> and <img src=x>");

  expect(container).toHaveTextContent("Use <tool> and <img src=x>");
  expect(container.querySelector("img")).toBeNull();
});
