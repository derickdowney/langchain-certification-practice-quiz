import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createBrowserRouter, RouterProvider } from "react-router";
import { routes } from "@/app/routes";
import { Disclaimer } from "@/features/show_disclaimer/Disclaimer";

const queryClient = new QueryClient();
const router = createBrowserRouter(routes);

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      {/* Outside the router, whose error pages replace everything inside it. */}
      <Disclaimer />
      <RouterProvider router={router} />
    </QueryClientProvider>
  );
}
