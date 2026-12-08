export const dynamic = "force-dynamic";

export async function GET() {
  const origin = process.env.ALTER_API_URL ?? "http://api:8000";
  const options = {
    cache: "no-store",
    signal: AbortSignal.timeout(5500),
  } as const;

  try {
    const [health, readiness, metadata] = await Promise.all([
      fetch(new URL("/health", origin), options),
      fetch(new URL("/ready", origin), options),
      fetch(new URL("/api/v1/system/info", origin), options),
    ]);
    if (
      !health.ok ||
      !metadata.ok ||
      (!readiness.ok && readiness.status !== 503)
    ) {
      throw new Error("Unexpected API response");
    }
    const [live, ready, info] = await Promise.all([
      health.json(),
      readiness.json(),
      metadata.json(),
    ]);
    return Response.json(
      { live, ready, info },
      { headers: { "Cache-Control": "no-store" } },
    );
  } catch {
    return Response.json(
      { detail: "The ALTER API could not be reached." },
      { status: 503 },
    );
  }
}
