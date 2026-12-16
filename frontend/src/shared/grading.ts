/**
 * Whether `selected` holds exactly the ids of the correct choices. There is no partial credit.
 * Order and repeated ids don't matter, and an id the question doesn't have is wrong.
 *
 * `backend/shared/grading.py` repeats this rule, and the server's result is the one that is
 * saved. Both are tested against `grading-cases.json`: start any change there.
 */
export function isCorrect(
  choices: readonly { id: number; correct: boolean }[],
  selected: readonly number[],
): boolean {
  const correctIds = new Set(
    choices.filter((choice) => choice.correct).map((choice) => choice.id),
  );
  const selectedIds = new Set(selected);
  return (
    selectedIds.size === correctIds.size &&
    [...selectedIds].every((id) => correctIds.has(id))
  );
}
