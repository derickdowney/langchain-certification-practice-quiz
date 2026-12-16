import type { RouteObject } from "react-router";
import { HomePage } from "@/features/home/HomePage";
import { TakeQuizPage } from "@/features/take_quiz/TakeQuizPage";

// One line per feature page.
export const routes: RouteObject[] = [
  { path: "/", element: <HomePage /> },
  { path: "/quiz", element: <TakeQuizPage /> },
];
