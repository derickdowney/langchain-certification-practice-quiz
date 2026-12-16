import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { StrictMode } from "react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { TakeQuizPage } from "@/features/take_quiz/TakeQuizPage";
import type {
  BankQuestion,
  QuestionBank,
  QuestionType,
} from "@/shared/question_bank/bank";
import { useQuestionBank } from "@/shared/question_bank/useQuestionBank";

vi.mock("@/shared/question_bank/useQuestionBank");

beforeEach(() => {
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
    <MemoryRouter>
      <TakeQuizPage />
    </MemoryRouter>
  </StrictMode>
);

function renderQuiz() {
  vi.mocked(useQuestionBank).mockReturnValue({ status: "ready", bank });
  return render(page);
}

const button = (name: string) => screen.getByRole("button", { name });
const choice = (name: RegExp) => screen.getByRole("radio", { name });
const status = () => screen.getByRole("status");

async function answerSky(user: ReturnType<typeof userEvent.setup>) {
  await user.click(choice(/Blue/));
  await user.click(button("Check answer"));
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
  expect(button("Check answer")).toBeDisabled();

  await user.click(choice(/Blue/));
  await user.click(button("Check answer"));

  expect(status()).toHaveTextContent(/^Correct$/);
  expect(choice(/^Blue Correct answer ?Your answer$/)).toBeDisabled();
  expect(choice(/^Red$/)).toBeDisabled();
  expect(button("Next question")).toHaveFocus();
});

test("a wrong answer shows the correct one", async () => {
  const user = userEvent.setup();
  renderQuiz();

  await user.click(choice(/Red/));
  await user.click(button("Check answer"));

  expect(status()).toHaveTextContent("Incorrect");
  expect(choice(/^Red Your answer$/)).toBeChecked();
  expect(choice(/^Blue Correct answer$/)).not.toBeChecked();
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
  expect(button("Check answer")).toBeDisabled();
});

test("a multiple select answer without every correct choice is wrong", async () => {
  const user = userEvent.setup();
  renderQuiz();
  await answerSky(user);

  expect(screen.getByText("Select all that apply.")).toBeInTheDocument();
  const two = screen.getByRole("checkbox", { name: /Two/ });
  await user.click(two);
  await user.click(two);
  expect(button("Check answer")).toBeDisabled();
  await user.click(two);
  await user.click(button("Check answer"));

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

test("the last question leads to the end", async () => {
  const user = userEvent.setup();
  renderQuiz();
  await answerSky(user);
  await user.click(screen.getByRole("checkbox", { name: /Two/ }));
  await user.click(screen.getByRole("checkbox", { name: /Four/ }));
  await user.click(button("Check answer"));
  expect(status()).toHaveTextContent(/^Correct$/);
  await user.click(button("Next question"));

  await user.click(choice(/False/));
  await user.click(button("Check answer"));
  await user.click(button("See results"));

  expect(
    screen.getByRole("heading", { name: "Quiz finished" }),
  ).toBeInTheDocument();
  expect(screen.getByRole("link")).toHaveAttribute("href", "/");
});
