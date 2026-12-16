import { expect, test } from "vitest";
import { isCorrect } from "@/shared/grading";
// The backend's copy of the rule is tested against the same file.
import cases from "@/shared/grading-cases.json";

test.each(cases)("$name", ({ choices, selected, right }) => {
  expect(isCorrect(choices, selected)).toBe(right);
});
