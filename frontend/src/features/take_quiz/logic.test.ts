import { expect, test } from "vitest";
import {
  answeredQuestions,
  answerQuestion,
  isFinished,
  nextQuestion,
  shuffle,
  startQuiz,
} from "@/features/take_quiz/logic";
import type {
  BankQuestion,
  QuestionBank,
  QuestionType,
} from "@/shared/question_bank/bank";

function question(
  id: string,
  type: QuestionType,
  texts: string[],
): BankQuestion {
  return {
    id,
    revision_id: 1,
    type,
    section: "build",
    topic: ["Course"],
    prompt: id,
    choices: texts.map((text, i) => ({ id: i, text, correct: i === 0 })),
    tags: [],
  };
}

const bank: QuestionBank = {
  format: 1,
  version: "a",
  topics: [["Course"]],
  questions: [
    question("one", "single_choice", ["A", "B", "C", "D"]),
    question("two", "true_false", ["True", "False"]),
    question("three", "multiple_select", ["A", "B", "C", "D"]),
  ],
};

// With this, a shuffle moves the first item to the end.
const zero = () => 0;

test("shuffle gives a new list in the order that random picks", () => {
  const items = ["a", "b", "c"];
  expect(shuffle(items, zero)).toEqual(["b", "c", "a"]);
  // Just under 1 swaps each item with itself.
  expect(shuffle(items, () => 0.999)).toEqual(["a", "b", "c"]);
  expect(items).toEqual(["a", "b", "c"]);
});

test("a quiz has every question once, shuffled, and nothing answered", () => {
  const quiz = startQuiz("quiz-1", bank, zero);

  expect(quiz.questions.map((q) => q.id)).toEqual(["two", "three", "one"]);
  expect(quiz).toMatchObject({
    bankVersion: "a",
    topics: [["Course"]],
    answers: [],
    position: 0,
  });
});

test("choices are shuffled and keep their ids, except true/false", () => {
  const [trueFalse, multiple, single] = startQuiz(
    "quiz-1",
    bank,
    zero,
  ).questions;

  expect(trueFalse.choices).toEqual(bank.questions[1].choices);
  for (const shuffled of [single, multiple]) {
    expect(shuffled.choices).toEqual([
      { id: 1, text: "B", correct: false },
      { id: 2, text: "C", correct: false },
      { id: 3, text: "D", correct: false },
      { id: 0, text: "A", correct: true },
    ]);
  }
});

test("starting a quiz doesn't change the bank", () => {
  const before = structuredClone(bank);
  startQuiz("quiz-1", bank, zero);
  expect(bank).toEqual(before);
});

test("the first answer to a question counts", () => {
  const answered = answerQuestion(startQuiz("quiz-1", bank, zero), [1]);
  expect(answered.answers).toEqual([[1]]);
  expect(answerQuestion(answered, [0])).toBe(answered);
});

test("nextQuestion waits for an answer", () => {
  const quiz = startQuiz("quiz-1", bank, zero);
  expect(nextQuestion(quiz)).toBe(quiz);
  expect(nextQuestion(answerQuestion(quiz, [0])).position).toBe(1);
});

test("the quiz is finished after the last question", () => {
  let quiz = startQuiz("quiz-1", bank, zero);
  for (const choice of [0, 1, 2]) {
    expect(isFinished(quiz)).toBe(false);
    quiz = nextQuestion(answerQuestion(quiz, [choice]));
  }

  expect(isFinished(quiz)).toBe(true);
  expect(quiz.answers).toEqual([[0], [1], [2]]);
  expect(answerQuestion(quiz, [0])).toBe(quiz);
  expect(nextQuestion(quiz)).toBe(quiz);
});

test("answeredQuestions pairs each question with its answer", () => {
  let quiz = nextQuestion(answerQuestion(startQuiz("quiz-1", bank, zero), [1]));
  expect(answeredQuestions(quiz)).toEqual([
    { question: quiz.questions[0], selected: [1] },
  ]);

  quiz = answerQuestion(quiz, [0, 2]);
  expect(answeredQuestions(quiz)[1]).toEqual({
    question: quiz.questions[1],
    selected: [0, 2],
  });
});
