import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { StrictMode } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { TakeQuizPage } from "@/features/take_quiz/TakeQuizPage";
import type {
  BankQuestion,
  QuestionBank,
  QuestionType,
} from "@/shared/question_bank/bank";
import { useQuestionBank } from "@/shared/question_bank/useQuestionBank";
import { recordAction } from "@/shared/telemetry";

vi.mock("@/shared/question_bank/useQuestionBank");
vi.mock("@/shared/telemetry");

beforeEach(() => {
  vi.mocked(recordAction).mockClear();
  // A shuffle then moves the first item to the end.
  vi.spyOn(Math, "random").mockReturnValue(0);
});

afterEach(() => {
  vi.restoreAllMocks();
});

function question(
  prompt: string,
  type: QuestionType,
  choices: Record<string, boolean>,
): BankQuestion {
  return {
    id: prompt,
    revision_id: 1,
    type,
    section: "build",
    topic: ["Course"],
    prompt,
    choices: Object.entries(choices).map(([text, correct], id) => ({
      id,
      text,
      correct,
    })),
    tags: [],
  };
}

// The quiz asks these in the order: sky, even numbers, sun.
const bank: QuestionBank = {
  format: 1,
  version: "a",
  topics: [["Course"]],
  questions: [
    question("The sun is cold.", "true_false", { True: false, False: true }),
    question("What color is the sky?", "single_choice", {
      Red: false,
      Blue: true,
      Green: false,
      Pink: false,
    }),
    question("Which are even?", "multiple_select", {
      Two: true,
      Three: false,
      Four: true,
      Five: false,
    }),
  ],
};

const page = (
  <StrictMode>
    <TakeQuizPage
      renderResults={(quiz) => (
        <p>Finished with {JSON.stringify(quiz.answers)}</p>
      )}
    />
  </StrictMode>
);

function renderQuiz() {
  vi.mocked(useQuestionBank).mockReturnValue({ status: "ready", bank });
  return render(page);
}

const button = (name: string) => screen.getByRole("button", { name });
// In single choice and true/false questions, each choice is a button.
const choice = (name: RegExp) => screen.getByRole("button", { name });
const status = () => screen.getByRole("status");

async function answerSky(user: ReturnType<typeof userEvent.setup>) {
  await user.click(choice(/Blue/));
  await user.click(button("Next question"));
}

test("says that the questions are loading", () => {
  vi.mocked(useQuestionBank).mockReturnValue({ status: "loading" });
  render(page);
  expect(screen.getByText("Loading the questions…")).toBeInTheDocument();
});

test("offers to try again when the questions can't be loaded", async () => {
  const retry = vi.fn();
  vi.mocked(useQuestionBank).mockReturnValue({ status: "error", retry });
  render(page);

  expect(
    screen.getByText("The questions couldn't be loaded."),
  ).toBeInTheDocument();
  await userEvent.click(button("Try again"));
  expect(retry).toHaveBeenCalledOnce();
});

test("says when there are no questions", () => {
  vi.mocked(useQuestionBank).mockReturnValue({
    status: "ready",
    bank: { ...bank, questions: [] },
  });
  render(page);
  expect(screen.getByText("There are no questions yet.")).toBeInTheDocument();
});

test("a right answer is marked, and can't be changed", async () => {
  const user = userEvent.setup();
  renderQuiz();

  expect(
    screen.getByRole("group", { name: "What color is the sky?" }),
  ).toBeInTheDocument();
  expect(status()).toBeEmptyDOMElement();
  expect(screen.queryByRole("button", { name: "Submit" })).toBeNull();

  await user.click(choice(/Blue/));

  expect(status()).toHaveTextContent(/^Correct$/);
  expect(choice(/^Blue Correct answer ?Your answer$/)).toBeDisabled();
  expect(choice(/^Red$/)).toBeDisabled();
  expect(button("Next question")).toHaveFocus();
});

test("a wrong answer shows the correct one", async () => {
  const user = userEvent.setup();
  renderQuiz();

  await user.click(choice(/Red/));

  expect(status()).toHaveTextContent("Incorrect");
  expect(choice(/^Red Your answer$/)).toBeInTheDocument();
  expect(choice(/^Blue Correct answer$/)).toBeInTheDocument();
  expect(choice(/^Green$/)).toBeInTheDocument();
});

test("the next question gets the focus, with nothing selected", async () => {
  const user = userEvent.setup();
  renderQuiz();
  expect(
    screen.getByRole("heading", { name: "Question 1 of 3" }),
  ).toHaveFocus();

  await answerSky(user);

  expect(
    screen.getByRole("heading", { name: "Question 2 of 3" }),
  ).toHaveFocus();
  expect(button("Submit")).toBeDisabled();
});

test("a multiple select answer without every correct choice is wrong", async () => {
  const user = userEvent.setup();
  renderQuiz();
  await answerSky(user);

  expect(screen.getByText("Select all that apply.")).toBeInTheDocument();
  const two = screen.getByRole("checkbox", { name: /Two/ });
  await user.click(two);
  await user.click(two);
  expect(button("Submit")).toBeDisabled();
  await user.click(two);
  expect(status()).toBeEmptyDOMElement(); // Ticking a box submits nothing.
  await user.click(button("Submit"));

  expect(status()).toHaveTextContent("Incorrect");
  expect(
    screen.getByRole("checkbox", { name: /^Four Correct answer$/ }),
  ).not.toBeChecked();
});

test("a newer bank doesn't change a quiz in progress", async () => {
  const user = userEvent.setup();
  const { rerender } = renderQuiz();
  await answerSky(user);

  vi.mocked(useQuestionBank).mockReturnValue({
    status: "ready",
    bank: { ...bank, version: "b", questions: bank.questions.slice(0, 1) },
  });
  rerender(page);
  expect(
    screen.getByRole("heading", { name: "Question 2 of 3" }),
  ).toBeInTheDocument();
});

test("the last question leads to the results, with every answer", async () => {
  const user = userEvent.setup();
  renderQuiz();
  await answerSky(user);
  await user.click(screen.getByRole("checkbox", { name: /Two/ }));
  await user.click(screen.getByRole("checkbox", { name: /Four/ }));
  await user.click(button("Submit"));
  expect(status()).toHaveTextContent(/^Correct$/);
  await user.click(button("Next question"));

  await user.click(choice(/False/));
  await user.click(button("See results"));

  expect(screen.getByText("Finished with [[1],[0,2],[1]]")).toBeInTheDocument();
});

test("the arrow keys move between choices without submitting one", async () => {
  const user = userEvent.setup();
  renderQuiz();

  await user.tab();
  expect(choice(/Blue/)).toHaveFocus();
  await user.keyboard("{ArrowDown}{ArrowDown}");
  expect(choice(/Pink/)).toHaveFocus();
  await user.keyboard("{ArrowDown}{ArrowDown}");
  expect(choice(/Blue/)).toHaveFocus();
  await user.keyboard("{ArrowUp}");
  expect(choice(/Red/)).toHaveFocus();
  expect(status()).toBeEmptyDOMElement();

  await user.keyboard("{Enter}");
  expect(status()).toHaveTextContent("Incorrect");
  expect(choice(/^Red Your answer$/)).toBeInTheDocument();
  expect(button("Next question")).toHaveFocus();
});

test("records the start, each answer and the finish once", async () => {
  const user = userEvent.setup();
  renderQuiz();
  await answerSky(user);
  await user.click(screen.getByRole("checkbox", { name: /Two/ }));
  await user.click(button("Submit")); // Wrong: Four is even too.
  await user.click(button("Next question"));
  await user.click(choice(/False/));
  await user.click(button("See results"));

  const calls = vi.mocked(recordAction).mock.calls;
  expect(calls.map(([name]) => name)).toEqual([
    "quiz.start",
    "quiz.answer",
    "quiz.answer",
    "quiz.answer",
    "quiz.finish",
  ]);
  const quiz = {
    "quiz.id": calls[0][1]["quiz.id"],
    "quiz.mode": "practice",
    "quiz.order": "shuffled",
    "quiz.question_count": 3,
    "bank.version": "a",
  };
  expect(quiz["quiz.id"]).toMatch(/^[0-9a-f-]{36}$/);
  expect(calls[0][1]).toEqual(quiz);
  expect(calls[1][1]).toEqual({
    ...quiz,
    "question.id": "What color is the sky?",
    "question.revision_id": 1,
    "question.type": "single_choice",
    "question.section": "build",
    "answer.correct": true,
  });
  expect(calls[2][1]).toEqual({
    ...quiz,
    "question.id": "Which are even?",
    "question.revision_id": 1,
    "question.type": "multiple_select",
    "question.section": "build",
    "answer.correct": false,
  });
  expect(calls[3][1]).toMatchObject(quiz);
  expect(calls[4][1]).toEqual({
    ...quiz,
    "quiz.correct_count": 2,
    "quiz.score_percent": 66,
  });
});
