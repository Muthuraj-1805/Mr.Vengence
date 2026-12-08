import { backend } from "@/lib/owner-api";

const routes: Record<string, string[]> = {
  GET: [
    "setup/status",
    "auth/me",
    "auth/sessions",
    "profile",
    "settings",
    "activity",
    "system/monitor",
  ],
  POST: [
    "setup/owner",
    "auth/login",
    "auth/logout",
    "auth/logout-all",
    "auth/change-password",
  ],
  PATCH: ["profile", "settings"],
};

async function proxy(
  request: Request,
  context: { params: Promise<{ path: string[] }> },
) {
  const path = (await context.params).path.join("/");
  const allowed =
    routes[request.method]?.includes(path) ||
    (request.method === "DELETE" &&
      /^auth\/sessions\/[0-9a-f-]{36}$/i.test(path));
  if (!allowed) return Response.json({ detail: "Not found" }, { status: 404 });

  const origin = request.headers.get("origin");
  const expected = process.env.ALTER_WEB_ORIGIN ?? "http://127.0.0.1:3000";
  if (request.method !== "GET" && origin !== expected) {
    return Response.json(
      { detail: "Request origin rejected" },
      { status: 403 },
    );
  }
  const headers = new Headers();
  for (const key of ["cookie", "content-type", "origin", "x-csrf-token"]) {
    const value = request.headers.get(key);
    if (value) headers.set(key, value);
  }
  try {
    const body = request.body ? await request.text() : undefined;
    if (body && new TextEncoder().encode(body).length > 16384) {
      return Response.json({ detail: "Request too large" }, { status: 413 });
    }
    const result = await backend(
      "/api/v1/" + path + new URL(request.url).search,
      {
        method: request.method,
        headers,
        body,
      },
    );
    const output = new Headers({
      "cache-control": "no-store",
      "content-type": "application/json",
    });
    for (const key of ["set-cookie", "retry-after", "x-request-id"]) {
      const value = result.headers.get(key);
      if (value) output.set(key, value);
    }
    return new Response(result.body, {
      status: result.status,
      headers: output,
    });
  } catch {
    return Response.json({ detail: "Service unavailable" }, { status: 503 });
  }
}

export { proxy as GET, proxy as POST, proxy as PATCH, proxy as DELETE };
