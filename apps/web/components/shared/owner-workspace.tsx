"use client";

import { useEffect, useState } from "react";

type View =
  | "overview"
  | "profile"
  | "settings"
  | "security"
  | "sessions"
  | "activity"
  | "logout";
type Identity = {
  owner: {
    display_name: string;
    status: string;
    last_login_at: string;
    password_changed_at: string;
  };
  session: Session;
  csrf_token: string;
};
type Session = {
  id: string;
  current: boolean;
  created_at: string;
  last_seen_at: string;
  expires_at: string;
};
type Entry = {
  id: string;
  event_type: string;
  outcome: string;
  occurred_at: string;
};
type Activity = { items: Entry[]; has_more: boolean };
type Preferences = Record<string, string | number | boolean | null>;
type Monitor = { uptime_seconds: number; worker_available: boolean | null };

export async function ownerRequest<T>(
  path: string,
  options?: RequestInit,
): Promise<T> {
  const response = await fetch("/api/owner/" + path, {
    ...options,
    cache: "no-store",
  });
  const data = await response.json();
  if (!response.ok) {
    if (response.status === 401 && path !== "auth/change-password") {
      window.location.replace("/login");
    }
    throw new Error(
      data.errors?.length ? "Check the submitted values." : data.detail,
    );
  }
  return data as T;
}

export function OwnerWorkspace({ view }: { view: View }) {
  const [identity, setIdentity] = useState<Identity>();
  const [sessions, setSessions] = useState<Session[]>([]);
  const [activity, setActivity] = useState<Activity>({
    items: [],
    has_more: false,
  });
  const [preferences, setPreferences] = useState<Preferences>({});
  const [monitor, setMonitor] = useState<Monitor>();
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const options = { signal: controller.signal };
    async function load() {
      const account = await ownerRequest<Identity>("auth/me", options);
      if (view === "security" || view === "sessions")
        setSessions(
          (await ownerRequest<{ items: Session[] }>("auth/sessions", options))
            .items,
        );
      const values = await ownerRequest<Preferences>(
        view === "profile" ? "profile" : "settings",
        options,
      );
      setPreferences(values);
      if (view !== "profile")
        document.documentElement.dataset.theme = String(values.theme);
      if (view === "activity" || view === "overview" || view === "security") {
        setActivity(
          await ownerRequest<Activity>(
            "activity?page=" + page + "&size=" + (view === "activity" ? 20 : 5),
            options,
          ),
        );
      }
      if (view === "overview") {
        try {
          setMonitor(await ownerRequest<Monitor>("system/monitor", options));
        } catch {
          if (!controller.signal.aborted) setMonitor(undefined);
        }
      }
      if (!controller.signal.aborted) {
        setIdentity(account);
        setLoading(false);
      }
    }
    load().catch((failure: Error) => {
      if (!controller.signal.aborted) {
        setError(failure.message);
        setLoading(false);
      }
    });
    return () => controller.abort();
  }, [view, page, revision]);

  async function mutate(path: string, method: string, body?: object) {
    if (!identity) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await ownerRequest<{ authenticated?: boolean }>(path, {
        method,
        headers: {
          "content-type": "application/json",
          "x-csrf-token": identity.csrf_token,
        },
        body: body ? JSON.stringify(body) : undefined,
      });
      if (result.authenticated === false) {
        window.location.replace("/login");
        return;
      }
      if (view === "settings" && body && "theme" in body) {
        document.documentElement.dataset.theme = String(body.theme);
      }
      setNotice("Changes saved.");
      setRevision((value) => value + 1);
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Request failed.");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <p role="status">Loading…</p>;
  const feedback = (
    <>
      {error && (
        <p role="alert" className="text-rose-300">
          {error}
        </p>
      )}
      {notice && (
        <p role="status" className="text-emerald-300">
          {notice}
        </p>
      )}
    </>
  );
  if (!identity)
    return (
      <>
        {feedback}
        <button
          className="alter-button"
          onClick={() => {
            setLoading(true);
            setError("");
            setRevision(revision + 1);
          }}
        >
          Retry
        </button>
      </>
    );
  if (view === "logout")
    return (
      <>
        {feedback}
        <button
          disabled={busy}
          className="alter-button"
          onClick={() => mutate("auth/logout", "POST")}
        >
          Sign out
        </button>
      </>
    );

  if (view === "profile" || view === "settings") {
    const profile = view === "profile";
    return (
      <form
        key={JSON.stringify(preferences)}
        className="alter-panel grid gap-4 sm:grid-cols-2"
        onSubmit={(event) => {
          event.preventDefault();
          const values: Preferences = Object.fromEntries(
            [...new FormData(event.currentTarget)].map(([key, value]) => [
              key,
              String(value),
            ]),
          );
          if (profile) {
            for (const key of [
              "preferred_name",
              "professional_role",
              "biography",
            ]) {
              if (!values[key]) values[key] = null;
            }
          } else {
            values.idle_minutes = Number(values.idle_minutes);
            values.security_notifications =
              values.security_notifications === "on";
          }
          void mutate(view, "PATCH", values);
        }}
      >
        <Preference
          name="display_name"
          label={profile ? "Display name" : "Application display name"}
          values={preferences}
          required
          maxLength={80}
        />
        {profile ? (
          <>
            <Preference
              name="preferred_name"
              label="Preferred name"
              values={preferences}
              maxLength={120}
            />
            <Preference
              name="professional_role"
              label="Professional role"
              values={preferences}
              maxLength={120}
            />
            <label className="alter-field">
              Biography
              <textarea
                name="biography"
                defaultValue={String(preferences.biography ?? "")}
                maxLength={2000}
              />
            </label>
          </>
        ) : (
          <>
            <Select
              name="theme"
              label="Theme"
              values={preferences}
              options={["obsidian", "contrast"]}
            />
            <label className="alter-field">
              Idle timeout (minutes)
              <input
                type="number"
                name="idle_minutes"
                min={5}
                max={240}
                required
                defaultValue={Number(preferences.idle_minutes)}
              />
            </label>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                name="security_notifications"
                defaultChecked={Boolean(preferences.security_notifications)}
              />{" "}
              Show security activity on dashboard
            </label>
          </>
        )}
        <Preference
          name="language"
          label="Preferred language"
          values={preferences}
          required
          maxLength={24}
        />
        <Preference
          name="timezone"
          label="Timezone (IANA)"
          values={preferences}
          required
          maxLength={64}
        />
        <Select
          name="date_format"
          label="Date format"
          values={preferences}
          options={["YYYY-MM-DD", "DD/MM/YYYY", "MM/DD/YYYY"]}
        />
        <Select
          name="time_format"
          label="Time format"
          values={preferences}
          options={["24h", "12h"]}
        />
        <div className="space-y-2 sm:col-span-2">
          {feedback}
          <button className="alter-button" disabled={busy}>
            Save changes
          </button>
        </div>
      </form>
    );
  }

  if (view === "security" || view === "sessions")
    return (
      <div className="space-y-5">
        {feedback}
        <section className="alter-panel space-y-2">
          <p>Account status {identity.owner.status}</p>
          <p>
            Last successful sign-in{" "}
            {formatTime(identity.owner.last_login_at, preferences)}
          </p>
          <p>
            Password changed{" "}
            {formatTime(identity.owner.password_changed_at, preferences)}
          </p>
          <h2 className="pt-2 text-xl font-semibold">Active sessions</h2>
          {sessions.length === 0 && <p>No active sessions.</p>}
          <ul className="space-y-3">
            {sessions.map((session) => (
              <li
                className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-800 pb-2"
                key={session.id}
              >
                <span>
                  {session.current ? "Current session" : "Other session"} · Last
                  active {formatTime(session.last_seen_at, preferences)} ·
                  Expires {formatTime(session.expires_at, preferences)}
                </span>
                <button
                  className="alter-button"
                  disabled={busy}
                  onClick={() =>
                    mutate("auth/sessions/" + session.id, "DELETE")
                  }
                >
                  {session.current
                    ? "Revoke current session"
                    : "Revoke session"}
                </button>
              </li>
            ))}
          </ul>
          <div className="flex flex-wrap gap-2">
            <button
              className="alter-button"
              disabled={busy}
              onClick={() =>
                mutate("auth/logout-all?keep_current=true", "POST")
              }
            >
              Revoke other sessions
            </button>
            <button
              className="alter-button"
              disabled={busy}
              onClick={() => mutate("auth/logout-all", "POST")}
            >
              Sign out everywhere
            </button>
          </div>
        </section>
        {view === "security" && (
          <form
            className="alter-panel grid gap-3"
            onSubmit={(event) => {
              event.preventDefault();
              const form = event.currentTarget;
              const values = Object.fromEntries(new FormData(form));
              if (values.password !== values.confirmation) {
                setError("Passwords must match.");
                return;
              }
              void mutate("auth/change-password", "POST", values);
              form.reset();
            }}
          >
            <h2 className="text-xl font-semibold">Change password</h2>
            {[
              ["current_password", "Current password"],
              ["password", "New password"],
              ["confirmation", "Confirm new password"],
            ].map(([name, label]) => (
              <label className="alter-field" key={name}>
                {label}
                <input
                  name={name}
                  type="password"
                  required
                  minLength={name === "current_password" ? undefined : 12}
                  maxLength={128}
                  autoComplete={
                    name === "current_password"
                      ? "current-password"
                      : "new-password"
                  }
                />
              </label>
            ))}
            <button className="alter-button" disabled={busy}>
              Change password
            </button>
          </form>
        )}
        {view === "security" && (
          <>
            <Events
              items={activity.items}
              title="Recent security activity"
              preferences={preferences}
            />
            <p className="text-zinc-400">Autonomy controls · Planned</p>
          </>
        )}
      </div>
    );

  if (view === "activity")
    return (
      <div className="space-y-4">
        {feedback}
        <Events items={activity.items} preferences={preferences} />
        <div className="flex items-center gap-3">
          <button
            className="alter-button"
            disabled={page <= 1}
            onClick={() => {
              setLoading(true);
              setPage(page - 1);
            }}
          >
            Previous
          </button>
          <span>Page {page}</span>
          <button
            className="alter-button"
            disabled={!activity.has_more}
            onClick={() => {
              setLoading(true);
              setPage(page + 1);
            }}
          >
            Next
          </button>
        </div>
      </div>
    );

  return (
    <div className="space-y-5">
      {feedback}
      <section className="alter-panel space-y-2">
        <h2 className="text-xl font-semibold">{identity.owner.display_name}</h2>
        <p>Workspace {String(preferences.display_name ?? "ALTER")}</p>
        <p>Command centre operational. Establish your objectives.</p>
        <p>
          Authentication active · Session expires{" "}
          {formatTime(identity.session.expires_at, preferences)}
        </p>
        <p>
          Worker{" "}
          {monitor?.worker_available === true
            ? "Available"
            : monitor?.worker_available === false
              ? "No reply"
              : "Unknown"}
        </p>
        {monitor && <p>API uptime {monitor.uptime_seconds} seconds</p>}
      </section>
      {preferences.security_notifications !== false && (
        <Events
          items={activity.items}
          title="Recent security activity"
          preferences={preferences}
        />
      )}
      <section className="alter-panel">
        <h2 className="text-xl font-semibold">Development roadmap</h2>
        <ul className="mt-2 list-inside list-disc text-zinc-300">
          <li>Docker foundation · Implemented</li>
          <li>Owner authentication and application shell · Implemented</li>
          <li>Character, memory, discipline and model routing · Planned</li>
          <li>Autonomy, integrations and voice · Planned</li>
        </ul>
      </section>
    </div>
  );
}

function formatTime(value: string | undefined, preferences: Preferences) {
  if (!value) return "Unavailable";
  const date = new Date(value);
  const timeZone = String(preferences.timezone ?? "UTC");
  try {
    const parts = new Intl.DateTimeFormat("en", {
      timeZone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).formatToParts(date);
    const fields = Object.fromEntries(
      parts.map(({ type, value }) => [type, value]),
    );
    const template = String(preferences.date_format ?? "YYYY-MM-DD");
    const day = template
      .replace("YYYY", fields.year)
      .replace("MM", fields.month)
      .replace("DD", fields.day);
    return (
      day +
      " " +
      new Intl.DateTimeFormat(String(preferences.language ?? "en"), {
        timeZone,
        hour: "2-digit",
        minute: "2-digit",
        hour12: preferences.time_format === "12h",
      }).format(date)
    );
  } catch {
    return date.toISOString();
  }
}

function Events({
  items,
  title,
  preferences,
}: {
  items: Entry[];
  title?: string;
  preferences: Preferences;
}) {
  return (
    <section className="alter-panel space-y-2">
      {title && <h2 className="text-xl font-semibold">{title}</h2>}
      {items.length === 0 ? (
        <p>No events recorded.</p>
      ) : (
        <ul className="divide-y divide-zinc-800">
          {items.map((item) => (
            <li key={item.id} className="py-2">
              <span className="font-medium">
                {item.event_type.replaceAll(".", " ")}
              </span>{" "}
              · {item.outcome} ·{" "}
              <time dateTime={item.occurred_at}>
                {formatTime(item.occurred_at, preferences)}
              </time>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function Preference({
  name,
  label,
  values,
  required,
  maxLength,
}: {
  name: string;
  label: string;
  values: Preferences;
  required?: boolean;
  maxLength: number;
}) {
  return (
    <label className="alter-field">
      {label}
      <input
        name={name}
        maxLength={maxLength}
        defaultValue={String(values[name] ?? "")}
        required={required}
      />
    </label>
  );
}

function Select({
  name,
  label,
  values,
  options,
}: {
  name: string;
  label: string;
  values: Preferences;
  options: string[];
}) {
  return (
    <label className="alter-field">
      {label}
      <select name={name} defaultValue={String(values[name] ?? options[0])}>
        {options.map((value) => (
          <option key={value}>{value}</option>
        ))}
      </select>
    </label>
  );
}
