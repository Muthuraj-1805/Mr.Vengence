import "server-only";

import { cookies } from "next/headers";

export function backend(path: string, options: RequestInit = {}) {
  return fetch(new URL(path, process.env.ALTER_API_URL ?? "http://api:8000"), {
    ...options,
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(6000),
  });
}

export async function ownerSession() {
  const token = (await cookies()).get("alter_session")?.value;
  if (!token) return null;
  const result = await backend("/api/v1/auth/me", {
    headers: { cookie: "alter_session=" + token },
  });
  if (result.status === 401) return null;
  if (!result.ok) throw new Error("Authentication unavailable");
  return result.json();
}

export async function setupRequired() {
  const response = await backend("/api/v1/setup/status");
  if (!response.ok) throw new Error("Setup status unavailable");
  return (await response.json()).required as boolean;
}
