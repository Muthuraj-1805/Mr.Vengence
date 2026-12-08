import { afterEach, expect, test, vi } from "vitest";
import { GET } from "@/app/api/status/route";

afterEach(() => {
  vi.unstubAllGlobals();
});

test("forwards live metadata and degraded dependency state", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValueOnce(Response.json({ status: "ok" }))
      .mockResolvedValueOnce(
        Response.json(
          { status: "unavailable", services: { database: false, redis: true } },
          { status: 503 },
        ),
      )
      .mockResolvedValueOnce(Response.json({ version: "0.1.0" })),
  );

  const response = await GET();
  expect(response.status).toBe(200);
  expect(await response.json()).toEqual({
    live: { status: "ok" },
    ready: {
      status: "unavailable",
      services: { database: false, redis: true },
    },
    info: { version: "0.1.0" },
  });
});

test("returns a safe error when the backend is unreachable", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockRejectedValue(new Error("private endpoint")),
  );
  const response = await GET();
  expect(response.status).toBe(503);
  expect(await response.text()).not.toContain("private endpoint");
});
