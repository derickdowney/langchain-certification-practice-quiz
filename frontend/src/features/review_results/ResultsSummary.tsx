import { useEffect, useRef } from "react";
import { Link } from "react-router";
import {
  percent,
  score,
  scoreByTopic,
  type AnsweredQuestion,
  type TopicScore,
} from "@/features/review_results/logic";

interface ResultsSummaryProps {
  answered: readonly AnsweredQuestion[];
  /** Every topic's path, in course order. */
  topics: readonly string[][];
}

export function ResultsSummary({ answered, topics }: ResultsSummaryProps) {
  const headingRef = useRef<HTMLHeadingElement>(null);
  const overall = score(answered);
  const topicScores = scoreByTopic(answered, topics);

  // So that screen readers notice the results, as with each new question.
  useEffect(() => headingRef.current?.focus(), []);

  return (
    <div className="results">
      <h1 ref={headingRef} tabIndex={-1}>
        Your results
      </h1>
      <p>Your score: {percent(overall)}%</p>
      <p>
        Out of {overall.total} total questions, you got {overall.correct}{" "}
        correct and {overall.total - overall.correct} wrong.
      </p>
      <h2>Score per Topic</h2>
      <TopicTable
        caption="Topics with Any Incorrect Answers"
        className="topics-missed"
        scores={topicScores.filter(({ correct, total }) => correct < total)}
      />
      <TopicTable
        caption="Topics with All Correct Answers"
        className="topics-all-correct"
        scores={topicScores.filter(({ correct, total }) => correct === total)}
      />
      <Link to="/">Back to the start</Link>
    </div>
  );
}

interface TopicTableProps {
  caption: string;
  className: string;
  scores: readonly TopicScore[];
}

/** One section of the topics, or nothing if no topic belongs in it. */
function TopicTable({ caption, className, scores }: TopicTableProps) {
  if (scores.length === 0) {
    return null;
  }
  return (
    <table className={className}>
      <caption>{caption}</caption>
      <tbody>
        {scores.map(({ topic, correct, total }) => (
          <tr key={topic.join("\n")}>
            <th scope="row">{topic.join(" → ")}</th>
            <td>
              {correct} of {total}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
