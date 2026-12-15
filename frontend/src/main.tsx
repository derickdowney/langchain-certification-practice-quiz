import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@/app/global.css";
import { App } from "@/app/App";
import { startTelemetry } from "@/shared/telemetry";

// Before rendering, so the first fetch calls are traced.
startTelemetry();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
