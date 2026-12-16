import type { BankQuestion, QuestionBank } from "@/shared/question_bank/bank";

/** A quiz in progress. Plain data, so it can be saved as JSON. */
export interface Quiz {
  /** A random ID, which ties the quiz's traces together. */
  id: string;
  bankVersion: string;
  /** Every topic's path, in course order. */
  topics: string[][];
  /** In quiz order, each with its choices in the order shown. */
  questions: BankQuestion[];
  /** `answers[i]` has the ids of the choices selected for `questions[i]`. */
  answers: number[][];
  /** The question on screen. The quiz is finished when this equals `questions.length`. */
  position: number;
}

/** A number from 0 up to, but not including, 1, as `Math.random` gives. */
export type Random = () => number;

/** A shuffled copy (Fisher–Yates): every order is equally likely. */
export function shuffle<T>(items: readonly T[], random: Random): T[] {
  const shuffled = [...items];
  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
  }
  return shuffled;
}

export function startQuiz(
  id: string,
  bank: QuestionBank,
  random: Random = Math.random,
): Quiz {
  return {
    id,
    bankVersion: bank.version,
    topics: bank.topics,
    questions: shuffle(bank.questions, random).map((question) =>
      // True always comes before False.
      question.type === "true_false"
        ? question
        : { ...question, choices: shuffle(question.choices, random) },
    ),
    answers: [],
    position: 0,
  };
}

export function isFinished(quiz: Quiz): boolean {
  return quiz.position >= quiz.questions.length;
}

/** Whether the question on screen has an answer. */
export function isAnswered(quiz: Quiz): boolean {
  return quiz.answers.length > quiz.position;
}

/** Record the answer to the question on screen. Its first answer counts. */
export function answerQuestion(quiz: Quiz, selected: readonly number[]): Quiz {
  if (isFinished(quiz) || isAnswered(quiz)) {
    return quiz;
  }
  return { ...quiz, answers: [...quiz.answers, [...selected]] };
}

/** Move on, but only once the question on screen is answered. */
export function nextQuestion(quiz: Quiz): Quiz {
  return isAnswered(quiz) ? { ...quiz, position: quiz.position + 1 } : quiz;
}

/** Each answered question with the ids of its selected choices, in quiz order. */
export function answeredQuestions(
  quiz: Quiz,
): { question: BankQuestion; selected: number[] }[] {
  return quiz.answers.map((selected, i) => ({
    question: quiz.questions[i],
    selected,
  }));
}
