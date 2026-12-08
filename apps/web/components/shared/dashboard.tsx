"use client";

import { Activity, Database, Radio, Server } from "lucide-react";
import { useEffect, useState } from "react";
import { Card } from "@/components/ui/card";

export interface SystemStatus {
  live: { status: string };
  ready: { status: string; services: { database: boolean; redis: boolean } };
  info: { version: string; environment: string; phase: number };
}

export function StatusPanel({ status }: { status: SystemStatus }) {
  const items = [
    {
      label: "ALTER application",
      value: status.ready.status === "ready" ? "Ready" : "Degraded",
      icon: Activity,
      ok: status.ready.status === "ready",
    },
    {
      label: "Backend",
      value: status.live.status === "ok" ? "Connected" : "Unavailable",
      icon: Server,
      ok: status.live.status === "ok",
    },
    {
      label: "PostgreSQL + pgvector",
      value: status.ready.services.database ? "Ready" : "Unavailable",
      icon: Database,
      ok: status.ready.services.database,
    },
    {
      label: "Redis",
      value: status.ready.services.redis ? "Ready" : "Unavailable",
      icon: Radio,
      ok: status.ready.services.redis,
    },
  ];

  return (
    <>
      <div className="grid gap-4 sm:grid-cols-2">
        {items.map(({ label, value, icon: Icon, ok }) => (
          <Card key={label} className="p-5">
            <Icon aria-hidden="true" className="mb-5 size-5 text-rose-300" />
            <h2 className="text-sm font-medium text-zinc-300">{label}</h2>
            <p
              className={
                ok
                  ? "mt-1 text-xl font-semibold text-emerald-300"
                  : "mt-1 text-xl font-semibold text-rose-300"
              }
            >
              {value}
            </p>
          </Card>
        ))}
      </div>
      <Card className="mt-6 p-5">
        <h2 className="text-sm font-semibold">Build information</h2>
        <dl className="mt-4 grid gap-4 sm:grid-cols-3">
          {Object.entries({
            Version: status.info.version,
            Environment: status.info.environment,
            Phase: status.info.phase,
          }).map(([label, value]) => (
            <div key={label}>
              <dt className="text-xs text-zinc-400">{label}</dt>
              <dd className="mt-1 font-mono text-sm">{value}</dd>
            </div>
          ))}
        </dl>
      </Card>
    </>
  );
}

export function Dashboard() {
  const [status, setStatus] = useState<SystemStatus>();
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/status", { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error("API unavailable");
        return response.json() as Promise<SystemStatus>;
      })
      .then(setStatus)
      .catch(() => {
        if (!controller.signal.aborted) setError(true);
      });
    return () => controller.abort();
  }, [attempt]);

  return (
    <>
      <h1 className="mb-8 text-4xl font-bold tracking-tight sm:text-5xl">
        Dashboard
      </h1>
      {error ? (
        <Card className="flex flex-wrap items-center justify-between gap-4 p-5">
          <p role="alert" className="text-rose-300">
            Could not reach the ALTER API.
          </p>
          <button
            className="cursor-pointer rounded-md bg-rose-800 px-4 py-2 text-sm font-semibold hover:bg-rose-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-rose-300"
            onClick={() => {
              setError(false);
              setAttempt(attempt + 1);
            }}
          >
            Retry
          </button>
        </Card>
      ) : status ? (
        <StatusPanel status={status} />
      ) : (
        <p role="status" className="text-zinc-400">
          Checking service status…
        </p>
      )}
    </>
  );
}
