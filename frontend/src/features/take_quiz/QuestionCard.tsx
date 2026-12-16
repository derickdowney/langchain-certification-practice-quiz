import {
  useEffect,
  useId,
  useRef,
  useState,
  type KeyboardEvent,
  type SubmitEvent,
} from "react";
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
  // Only for multiple select: the choices ticked so far.
  const [selected, setSelected] = useState<number[]>([]);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const id = useId();
  const multiple = question.type === "multiple_select";
  const answered = answer !== null;

  // Otherwise the focus stays at the bottom, and screen readers don't notice the new question.
  useEffect(() => headingRef.current?.focus(), []);

  // Answering disables the choices, which would lose the focus. Scrolling is separate, because
  // focus() doesn't scroll to a "Submit" button that has the focus already.
  useEffect(() => {
    if (answered) {
      buttonRef.current?.focus({ preventScroll: true });
      buttonRef.current?.scrollIntoView({ block: "nearest" });
    }
  }, [answered]);

  function tick(choiceId: number, checked: boolean) {
    const others = selected.filter((other) => other !== choiceId);
    setSelected(checked ? [...others, choiceId] : others);
  }

  function submit(event: SubmitEvent) {
    event.preventDefault();
    if (answered) {
      onNext();
    } else {
      onAnswer(selected);
    }
  }

  const right = answered && isCorrect(question.choices, answer);
  const buttonText = !answered
    ? "Submit"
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
      <fieldset
        aria-labelledby={`${id}-prompt`}
        disabled={answered}
        onKeyDown={moveWithArrowKeys}
      >
        {question.choices.map((choice) => {
          const chosen = answered && answer.includes(choice.id);
          const correct = answered && choice.correct;
          const className = [
            "choice",
            chosen && "choice-chosen",
            correct && "choice-correct",
          ]
            .filter(Boolean)
            .join(" ");
          const content = (
            <>
              <MarkdownText>{choice.text}</MarkdownText>
              {(chosen || correct) && (
                <span className="choice-marks">
                  {correct && <strong>Correct answer</strong>}
                  {chosen && <span>Your answer</span>}
                </span>
              )}
            </>
          );
          return multiple ? (
            <label key={choice.id} className={className}>
              <input
                type="checkbox"
                checked={selected.includes(choice.id)}
                onChange={(event) => tick(choice.id, event.target.checked)}
              />
              {content}
            </label>
          ) : (
            <button
              key={choice.id}
              type="button"
              className={className}
              onClick={() => onAnswer([choice.id])}
            >
              {content}
            </button>
          );
        })}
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
        // Picking a choice submits it, so there is no Submit button. It still takes up its space,
        // or the page would jump when "Next question" appears.
        style={{ visibility: multiple || answered ? "visible" : "hidden" }}
        disabled={!answered && selected.length === 0}
      >
        {buttonText}
      </button>
    </form>
  );
}

/** Up and Down move between the choices. They never pick one, because that could submit it. */
function moveWithArrowKeys(event: KeyboardEvent<HTMLFieldSetElement>) {
  const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
  const choices = [...event.currentTarget.elements] as HTMLElement[];
  const current = choices.indexOf(event.target as HTMLElement);
  if (step === undefined || current === -1) {
    return;
  }
  event.preventDefault(); // Otherwise the page scrolls as well.
  choices.at((current + step) % choices.length)?.focus();
}
