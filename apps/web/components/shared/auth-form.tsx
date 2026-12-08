"use client";

import { useState } from "react";

export function AuthForm({ setup = false }: { setup?: boolean }) {
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  return (
    <section className="mx-auto max-w-md rounded border border-red-950 bg-zinc-950 p-8">
      <p className="mb-4 text-sm tracking-[0.25em] text-rose-300">
        ALTER / THE RUTHLESS SELF
      </p>
      <h1 className="mb-2 text-3xl font-bold">
        {setup ? "Create owner account" : "Sign in"}
      </h1>
      <p className="mb-6 text-zinc-300">
        Identity verification required. Discipline begins with showing up.
      </p>
      <form
        className="space-y-4"
        onSubmit={async (event) => {
          event.preventDefault();
          const values = Object.fromEntries(new FormData(event.currentTarget));
          if (setup && values.password !== values.confirmation) {
            setMessage("Passwords must match.");
            return;
          }
          if (values.email === "") delete values.email;
          setBusy(true);
          setMessage("");
          try {
            const response = await fetch(
              "/api/owner/" + (setup ? "setup/owner" : "auth/login"),
              {
                method: "POST",
                headers: { "content-type": "application/json" },
                body: JSON.stringify(values),
              },
            );
            if (response.ok) {
              window.location.replace(setup ? "/login" : "/");
              return;
            }
            const result = await response.json();
            setMessage(
              result.errors?.length
                ? "Check the form and try again."
                : result.detail,
            );
          } catch {
            setMessage("Unable to connect. Try again.");
          } finally {
            setBusy(false);
          }
        }}
      >
        {setup && (
          <Field
            name="bootstrap_secret"
            label="Setup secret"
            type="password"
            autoComplete="off"
          />
        )}
        <Field name="username" label="Username" autoComplete="username" />
        {setup && (
          <>
            <Field
              name="display_name"
              label="Display name"
              autoComplete="name"
            />
            <Field
              name="email"
              label="Email (optional)"
              type="email"
              required={false}
              autoComplete="email"
            />
          </>
        )}
        <Field
          name="password"
          label="Password"
          type="password"
          autoComplete={setup ? "new-password" : "current-password"}
          minLength={setup ? 12 : undefined}
        />
        {setup && (
          <Field
            name="confirmation"
            label="Confirm password"
            type="password"
            autoComplete="new-password"
            minLength={12}
          />
        )}
        {message && (
          <p role="alert" className="text-rose-300">
            {message}
          </p>
        )}
        <button className="alter-button" disabled={busy}>
          {busy ? "Working…" : setup ? "Create account" : "Sign in"}
        </button>
      </form>
      <p className="mt-8 text-xs tracking-wide text-zinc-400">
        NO EXCUSES. NO SELF-DECEPTION. RELENTLESS EVOLUTION.
      </p>
    </section>
  );
}

function Field({
  name,
  label,
  type = "text",
  required = true,
  autoComplete,
  minLength,
}: {
  name: string;
  label: string;
  type?: string;
  required?: boolean;
  autoComplete: string;
  minLength?: number;
}) {
  return (
    <label className="alter-field">
      {label}
      <input
        name={name}
        type={type}
        required={required}
        autoComplete={autoComplete}
        minLength={minLength}
        maxLength={
          name === "email" ? 254 : name === "bootstrap_secret" ? 256 : 128
        }
      />
    </label>
  );
}
