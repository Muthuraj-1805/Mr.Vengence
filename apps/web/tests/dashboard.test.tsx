import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import { StatusPanel } from "@/components/shared/dashboard";

test("renders service and build metadata supplied by the backend", () => {
  const markup = renderToStaticMarkup(
    <StatusPanel
      status={{
        live: { status: "ok" },
        ready: {
          status: "unavailable",
          services: { database: false, redis: true },
        },
        info: { version: "9.8.7", environment: "testing", phase: 0 },
      }}
    />,
  );
  for (const value of [
    "Degraded",
    "Connected",
    "Unavailable",
    "9.8.7",
    "testing",
  ]) {
    expect(markup).toContain(value);
  }
});
