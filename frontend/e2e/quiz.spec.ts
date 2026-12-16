import { expect, test, type Page } from "@playwright/test";

interface Question {
  /** Part of the prompt, enough to recognize it. */
  prompt: string;
  /** The choices to pick. */
  pick: string[];
  multiple?: boolean;
  /** Answered wrong on purpose. */
  wrong?: boolean;
}

// The questions in e2e/content/. The quiz asks them in a random order.
const QUESTIONS: Question[] = [
  { prompt: "What color is a clear daytime sky?", pick: ["Blue"] },
  {
    prompt: "Select all the even numbers.",
    pick: ["2"], // Without 4, so it's only partly right.
    multiple: true,
    wrong: true,
  },
  { prompt: "What does this print?", pick: ["5"] },
  { prompt: "Water is wet.", pick: ["True"] },
  {
    prompt: "Which of these creates a Python dictionary?",
    pick: ['{"a": 1}'],
  },
  { prompt: "Which of these is NOT a fruit?", pick: ["Carrot"] },
  {
    prompt: "Select all the numbers greater than 10.",
    pick: ["12"],
    multiple: true,
  },
  { prompt: "How many apples are left?", pick: ["5"] },
  { prompt: "The sun is cold.", pick: ["True"], wrong: true },
  {
    prompt: "Select all the weekend days.",
    pick: ["Saturday", "Sunday"],
    multiple: true,
  },
];

/** Every test starts in a clean browser, so the disclaimer always comes first. */
async function acceptDisclaimer(page: Page) {
  await page.getByRole("button", { name: "I understand" }).click();
  await expect(page.getByRole("dialog")).toBeHidden();
}

async function questionOnScreen(page: Page): Promise<Question> {
  for (const question of QUESTIONS) {
    const choices = page.getByRole("group", { name: question.prompt });
    if ((await choices.count()) === 1) {
      return question;
    }
  }
  throw new Error("The question on screen isn't in QUESTIONS");
}

async function answer(page: Page, { pick, multiple }: Question) {
  for (const name of pick) {
    await page
      .getByRole(multiple ? "checkbox" : "button", { name, exact: true })
      .click();
  }
  if (multiple) {
    await page.getByRole("button", { name: "Submit" }).click();
  }
}

test("a visitor accepts the disclaimer, takes the quiz and sees the results", async ({
  page,
}) => {
  await page.goto("/");
  const dialog = page.getByRole("dialog");
  const start = page.getByRole("link", { name: "Start quiz" });
  await expect(page.getByText("10 questions ready")).toBeVisible();
  await expect(dialog).toBeVisible();

  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await expect(dialog).toBeVisible();
  // The dialog covers the page, so the link can't be clicked yet.
  await expect(start.click({ trial: true, timeout: 1000 })).rejects.toThrow();

  await acceptDisclaimer(page);
  await start.click();

  const seen = new Set<string>();
  for (let number = 1; number <= QUESTIONS.length; number++) {
    await expect(
      page.getByRole("heading", { name: `Question ${number} of 10` }),
    ).toBeVisible();
    const question = await questionOnScreen(page);
    seen.add(question.prompt);

    await answer(page, question);

    await expect(page.getByRole("status")).toHaveText(
      question.wrong ? "Incorrect" : "Correct",
    );
    await page
      .getByRole("button", {
        name: number < QUESTIONS.length ? "Next question" : "See results",
      })
      .click();
  }
  expect(seen.size).toBe(QUESTIONS.length);

  await expect(
    page.getByRole("heading", { name: "Your results" }),
  ).toBeVisible();
  await expect(page.getByText("Your score: 80%")).toBeVisible();
  await expect(
    page.getByText("Out of 10 total questions, you got 8 correct and 2 wrong."),
  ).toBeVisible();
  const rowsOf = (table: string) =>
    page.getByRole("table", { name: table }).getByRole("row");
  await expect(rowsOf("Topics with Any Incorrect Answers")).toHaveText([
    /Course A → Module 1 → Topic One\s*1 of 2$/,
    /Course B → Module 1 → Topic Four\s*1 of 2$/,
  ]);
  await expect(rowsOf("Topics with All Correct Answers")).toHaveText([
    /Course A → Module 1 → Topic Two → Subtopic Alpha\s*2 of 2$/,
    /Course A → Module 1 → Topic Two → Subtopic Beta\s*2 of 2$/,
    /Course A → Module 2 → Topic Three\s*2 of 2$/,
  ]);
});

test("a second visit has no dialog, and doesn't download the questions again", async ({
  page,
}) => {
  await page.goto("/");
  await acceptDisclaimer(page);
  await expect(page.getByText("10 questions ready")).toBeVisible();

  const bankResponse = page.waitForResponse("**/api/question-bank");
  await page.reload();

  expect((await bankResponse).status()).toBe(304);
  await expect(page.getByText("10 questions ready")).toBeVisible();
  await expect(page.getByRole("dialog")).toBeHidden();
});

test("a returning visitor can start a quiz while the API is down", async ({
  page,
}) => {
  await page.goto("/");
  await acceptDisclaimer(page);
  await expect(page.getByText("10 questions ready")).toBeVisible();

  await page.route("**/api/**", (route) => route.abort());
  await page.reload();
  await page.getByRole("link", { name: "Start quiz" }).click();

  await expect(
    page.getByRole("heading", { name: "Question 1 of 10" }),
  ).toBeVisible();
});
