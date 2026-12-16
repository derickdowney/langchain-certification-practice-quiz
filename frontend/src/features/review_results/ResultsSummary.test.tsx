import { render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { expect, test } from "vitest";
import type { AnsweredQuestion } from "@/features/review_results/logic";
import { ResultsSummary } from "@/features/review_results/ResultsSummary";

function answered(topic: string[], selected: number[]): AnsweredQuestion {
  return {
    question: {
      id: "q",
      revision_id: 1,
      type: "true_false",
      section: "build",
      topic,
      prompt: "True?",
      choices: [
        { id: 0, text: "True", correct: true },
        { id: 1, text: "False", correct: false },
      ],
      tags: [],
    },
    selected,
  };
}

const TOPICS = [["One"], ["Two"], ["Three"], ["Four"]].map((path) => [
  "Course",
  ...path,
]);

/** A quiz with one answer for each entry: the topic's name, and whether it was right. */
function renderResults(...answers: [string, boolean][]) {
  render(
    <MemoryRouter>
      <ResultsSummary
        answered={answers.map(([name, right]) =>
          answered(["Course", name], [right ? 0 : 1]),
        )}
        topics={TOPICS}
      />
    </MemoryRouter>,
  );
}

const MISSED = "Topics with Any Incorrect Answers";
const ALL_CORRECT = "Topics with All Correct Answers";

function rowsOf(table: string): (string | null)[] {
  return within(screen.getByRole("table", { name: table }))
    .getAllByRole("row")
    .map((row) => row.textContent);
}

test("shows the overall score, and takes the focus", () => {
  renderResults(["One", true], ["One", true], ["Two", false]);

  expect(screen.getByRole("heading", { name: "Your results" })).toHaveFocus();
  expect(
    screen.getByText(
      "Out of 3 total questions, you got 2 correct and 1 wrong.",
    ),
  ).toBeInTheDocument();
  expect(screen.getByText("Your score: 66%")).toBeInTheDocument();
  expect(
    screen.getByRole("link", { name: "Back to the start" }),
  ).toHaveAttribute("href", "/");
});

test("separates the topics with a wrong answer, each section in course order", () => {
  renderResults(
    ["Four", true],
    ["Three", false],
    ["Two", true],
    ["One", true],
    // Partly right still counts as missed.
    ["One", false],
  );

  expect(
    screen.getByRole("heading", { name: "Score per Topic" }),
  ).toBeInTheDocument();
  expect(screen.getAllByRole("table").map((table) => table.className)).toEqual([
    "topics-missed",
    "topics-all-correct",
  ]);
  expect(rowsOf(MISSED)).toEqual([
    "Course → One1 of 2",
    "Course → Three0 of 1",
  ]);
  expect(rowsOf(ALL_CORRECT)).toEqual([
    "Course → Two1 of 1",
    "Course → Four1 of 1",
  ]);
  expect(
    screen.getByRole("rowheader", { name: "Course → One" }),
  ).toBeInTheDocument();
});

test.each([
  ["every answer is right", true, ALL_CORRECT, MISSED],
  ["every topic has a wrong answer", false, MISSED, ALL_CORRECT],
])("leaves out the empty section when %s", (_name, right, shown, left) => {
  renderResults(["One", right], ["Two", right]);

  expect(screen.getByRole("table", { name: shown })).toBeInTheDocument();
  expect(screen.queryByText(left)).not.toBeInTheDocument();
});
