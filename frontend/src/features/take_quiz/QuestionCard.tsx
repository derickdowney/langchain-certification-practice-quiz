import { useEffect, useId, useRef, useState, type SubmitEvent } from "react";
import { isCorrect } from "@/shared/grading";
import type { BankQuestion } from "@/shared/question_bank/bank";
import { MarkdownText } from "@/shared/ui/MarkdownText";

interface QuestionCardProps {
  question: BankQuestion;
  number: number;
  total: number;
  /** The ids of the selected choices once the question is answered, otherwise null. */
  answer: readonly number[] | null;
  onAnswer: (selected: number[]) => void;
  onNext: () => void;
}

/** One question. Give it the question's id as its `key`, so each question starts fresh. */
export function QuestionCard({
  question,
  number,
  total,
  answer,
  onAnswer,
  onNext,
}: QuestionCardProps) {
  const [selected, setSelected] = useState<number[]>([]);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const id = useId();
  const multiple = question.type === "multiple_select";
  const answered = answer !== null;

  // Otherwise the focus stays at the bottom, and screen readers don't notice the new question.
  useEffect(() => headingRef.current?.focus(), []);

  function select(choiceId: number, checked: boolean) {
    if (multiple) {
      const others = selected.filter((other) => other !== choiceId);
      setSelected(checked ? [...others, choiceId] : others);
    } else {
      setSelected([choiceId]);
    }
  }

  function submit(event: SubmitEvent) {
    event.preventDefault();
    if (answered) {
      onNext();
    } else {
      // Enter also submits from a choice, which loses the focus once the choices are disabled.
      buttonRef.current?.focus();
      onAnswer(selected);
    }
  }

  const right = answered && isCorrect(question.choices, answer);
  const buttonText = !answered
    ? "Check answer"
    : number < total
      ? "Next question"
      : "See results";

  return (
    <form className="question-card" onSubmit={submit}>
      <h1 ref={headingRef} tabIndex={-1}>
        Question {number} of {total}
      </h1>
      <div id={`${id}-prompt`}>
        <MarkdownText>{question.prompt}</MarkdownText>
      </div>
      {multiple && <p>Select all that apply.</p>}
      <fieldset aria-labelledby={`${id}-prompt`} disabled={answered}>
        {question.choices.map((choice) => (
          <label
            key={choice.id}
            className={
              answered && choice.correct ? "choice choice-correct" : "choice"
            }
          >
            <input
              type={multiple ? "checkbox" : "radio"}
              name={`${id}-choice`}
              checked={selected.includes(choice.id)}
              onChange={(event) => select(choice.id, event.target.checked)}
            />
            <MarkdownText>{choice.text}</MarkdownText>
            {answered && (choice.correct || answer.includes(choice.id)) && (
              <span className="choice-marks">
                {choice.correct && <strong>Correct answer</strong>}
                {answer.includes(choice.id) && <span>Your answer</span>}
              </span>
            )}
          </label>
        ))}
      </fieldset>
      {/* Here from the start, so screen readers announce the text that appears in it. */}
      <p
        role="status"
        className={right ? "answer-status answer-right" : "answer-status"}
      >
        {answered && (right ? "Correct" : "Incorrect")}
      </p>
      <button
        ref={buttonRef}
        type="submit"
        className="primary-button"
        disabled={!answered && selected.length === 0}
      >
        {buttonText}
      </button>
    </form>
  );
}
