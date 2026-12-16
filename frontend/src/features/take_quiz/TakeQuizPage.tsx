import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  answeredQuestions,
  answerQuestion,
  isAnswered,
  isFinished,
  nextQuestion,
  startQuiz,
  type Quiz,
} from "@/features/take_quiz/logic";
import { QuestionCard } from "@/features/take_quiz/QuestionCard";
import { isCorrect } from "@/shared/grading";
import type { QuestionBank } from "@/shared/question_bank/bank";
import { useQuestionBank } from "@/shared/question_bank/useQuestionBank";
import { recordAction } from "@/shared/telemetry";

interface TakeQuizPageProps {
  /** Shown once the quiz is finished. The results are another slice, so the host passes them in. */
  renderResults: (quiz: Quiz) => ReactNode;
}

export function TakeQuizPage({ renderResults }: TakeQuizPageProps) {
  return (
    <main>
      <QuizLoader renderResults={renderResults} />
    </main>
  );
}

function QuizLoader({ renderResults }: TakeQuizPageProps) {
  const state = useQuestionBank();
  switch (state.status) {
    case "loading":
      return <p>Loading the questions…</p>;
    case "error":
      return (
        <>
          <p>The questions couldn't be loaded.</p>
          <button type="button" onClick={state.retry}>
            Try again
          </button>
        </>
      );
    case "ready":
      return state.bank.questions.length === 0 ? (
        <p>There are no questions yet.</p>
      ) : (
        <QuizInProgress bank={state.bank} renderResults={renderResults} />
      );
  }
}

function QuizInProgress({
  bank,
  renderResults,
}: TakeQuizPageProps & { bank: QuestionBank }) {
  // Built once, so a newer bank that arrives in the background doesn't change this quiz.
  const [quiz, setQuiz] = useState(() => startQuiz(crypto.randomUUID(), bank));

  // StrictMode runs effects twice in development, and the ref keeps its value between the two.
  const startRecorded = useRef(false);
  useEffect(() => {
    if (!startRecorded.current) {
      startRecorded.current = true;
      recordAction("quiz.start", quizAttributes(quiz));
    }
  }, [quiz]);

  // Recorded here and not in a setState updater, which StrictMode also runs twice.
  function answer(selected: number[]) {
    if (isAnswered(quiz)) {
      return;
    }
    setQuiz(answerQuestion(quiz, selected));
    const question = quiz.questions[quiz.position];
    recordAction("quiz.answer", {
      ...quizAttributes(quiz),
      "question.id": question.id,
      "question.revision_id": question.revision_id,
      "question.type": question.type,
      "question.section": question.section,
      "answer.correct": isCorrect(question.choices, selected),
    });
  }

  function next() {
    const moved = nextQuestion(quiz);
    setQuiz(moved);
    if (isFinished(moved)) {
      const correct = answeredQuestions(moved).filter(
        ({ question, selected }) => isCorrect(question.choices, selected),
      ).length;
      recordAction("quiz.finish", {
        ...quizAttributes(moved),
        "quiz.correct_count": correct,
        // Rounded down, as on the results page.
        "quiz.score_percent": Math.floor(
          (100 * correct) / moved.questions.length,
        ),
      });
    }
  }

  if (isFinished(quiz)) {
    return renderResults(quiz);
  }

  const question = quiz.questions[quiz.position];
  return (
    <QuestionCard
      key={question.id}
      question={question}
      number={quiz.position + 1}
      total={quiz.questions.length}
      answer={isAnswered(quiz) ? quiz.answers[quiz.position] : null}
      onAnswer={answer}
      onNext={next}
    />
  );
}

/** On every span of a quiz. The names are listed in plan/spec/observability.md. */
function quizAttributes(quiz: Quiz) {
  return {
    "quiz.id": quiz.id,
    "quiz.mode": "practice",
    "quiz.order": "shuffled",
    "quiz.question_count": quiz.questions.length,
    "bank.version": quiz.bankVersion,
  };
}
