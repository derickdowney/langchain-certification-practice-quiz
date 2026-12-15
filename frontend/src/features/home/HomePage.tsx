import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/shared/api";
import { SITE_NAME } from "@/shared/disclaimer";

// Placeholder: task 5C replaces this page with the quiz setup screen.
export function HomePage() {
  const health = useQuery({
    queryKey: ["health"],
    queryFn: () => apiGet<{ status: string }>("/health"),
  });

  const status = health.isPending
    ? "checking…"
    : health.isError
      ? "unreachable"
      : "ok";

  return (
    <main>
      <h1>{SITE_NAME}</h1>
      <p>API: {status}</p>
    </main>
  );
}
