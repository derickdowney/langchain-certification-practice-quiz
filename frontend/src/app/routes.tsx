import type { RouteObject } from "react-router";
import { HomePage } from "@/features/home/HomePage";

// One line per feature page.
export const routes: RouteObject[] = [{ path: "/", element: <HomePage /> }];
