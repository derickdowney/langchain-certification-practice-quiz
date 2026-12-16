import { useState } from "react";
import { Link } from "react-router";
import {
  answerQuestion,
  isAnswered,
  isFinished,
  nextQuestion,
  startQuiz,
} from "@/features/take_quiz/logic";
import { QuestionCard } from "@/features/take_quiz/QuestionCard";
import type { QuestionBank } from "@/shared/question_bank/bank";
import { useQuestionBank } from "@/shared/question_bank/useQuestionBank";

export function TakeQuizPage() {
  return (
    <main>
      <QuizLoader />
    </main>
  );
}

function QuizLoader() {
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
        <QuizInProgress bank={state.bank} />
      );
  }
}

function QuizInProgress({ bank }: { bank: QuestionBank }) {
  // Built once, so a newer bank that arrives in the background doesn't change this quiz.
  const [quiz, setQuiz] = useState(() => startQuiz(bank));

  if (isFinished(quiz)) {
    // Placeholder: task 3F shows the results here.
    return (
      <>
        <h1>Quiz finished</h1>
        <Link to="/">Back to the start</Link>
      </>
    );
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
