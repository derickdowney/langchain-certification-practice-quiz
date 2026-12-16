import { useState, type ReactNode } from "react";
import {
  answerQuestion,
  isAnswered,
  isFinished,
  nextQuestion,
  startQuiz,
  type Quiz,
} from "@/features/take_quiz/logic";
import { QuestionCard } from "@/features/take_quiz/QuestionCard";
import type { QuestionBank } from "@/shared/question_bank/bank";
import { useQuestionBank } from "@/shared/question_bank/useQuestionBank";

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
  const [quiz, setQuiz] = useState(() => startQuiz(bank));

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
      onAnswer={(selected) =>
        setQuiz((current) => answerQuestion(current, selected))
      }
      onNext={() => setQuiz(nextQuestion)}
    />
  );
}
