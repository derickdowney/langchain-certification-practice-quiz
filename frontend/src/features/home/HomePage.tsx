import { Link } from "react-router";
import { SITE_NAME } from "@/shared/disclaimer";
import { useQuestionBank } from "@/shared/question_bank/useQuestionBank";

// Placeholder: task 5C replaces this page with the quiz setup screen.
export function HomePage() {
  return (
    <main>
      <h1>{SITE_NAME}</h1>
      <BankStatus />
    </main>
  );
}

function BankStatus() {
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
      return (
        <>
          <p>{state.bank.questions.length} questions ready</p>
          <Link to="/quiz">Start quiz</Link>
        </>
      );
  }
}
