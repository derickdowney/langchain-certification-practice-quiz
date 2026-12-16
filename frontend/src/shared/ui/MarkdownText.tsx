import { toJsxRuntime } from "hast-util-to-jsx-runtime";
import bash from "highlight.js/lib/languages/bash";
import ini from "highlight.js/lib/languages/ini";
import json from "highlight.js/lib/languages/json";
import markdown from "highlight.js/lib/languages/markdown";
import python from "highlight.js/lib/languages/python";
import yaml from "highlight.js/lib/languages/yaml";
import { createLowlight } from "lowlight";
import type { ComponentProps } from "react";
import ReactMarkdown from "react-markdown";
import { Fragment, jsx, jsxs } from "react/jsx-runtime";

// Only the languages that questions use, because each one adds to the download. Their short names,
// such as `py`, work too. content/README.md lists them for authors.
const lowlight = createLowlight({ bash, ini, json, markdown, python, yaml });

/** Shows a prompt or a choice. Raw HTML in it shows as text, so `<tool>` is safe to write. */
export function MarkdownText({ children }: { children: string }) {
  return (
    <div className="markdown">
      <ReactMarkdown components={{ code: Code }}>{children}</ReactMarkdown>
    </div>
  );
}

function Code({ className, children }: ComponentProps<"code">) {
  // react-markdown names a code block's language in its class, e.g. `language-python`.
  const language = /^language-(\S+)/.exec(className ?? "")?.[1];
  // highlight() throws an error for a language it doesn't know.
  const highlighted =
    language && lowlight.registered(language)
      ? toJsxRuntime(lowlight.highlight(language, String(children)), {
          Fragment,
          jsx,
          jsxs,
        })
      : children;
  return <code className={className}>{highlighted}</code>;
}
