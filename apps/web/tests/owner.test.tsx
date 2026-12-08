import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, expect, test, vi } from "vitest";

import { AuthForm } from "@/components/shared/auth-form";
import { ownerRequest } from "@/components/shared/owner-workspace";

afterEach(() => {
  vi.unstubAllGlobals();
});

test("owner setup asks for bootstrap authorization and password confirmation", () => {
  const html = renderToStaticMarkup(<AuthForm setup />);
  expect(html).toContain('name="bootstrap_secret"');
  expect(html).toContain('name="confirmation"');
  expect(html).toMatch(/autocomplete="new-password"/i);
});

test("sign in uses password manager fields and omits setup inputs", () => {
  const html = renderToStaticMarkup(<AuthForm />);
  expect(html).toMatch(/autocomplete="username"/i);
  expect(html).toMatch(/autocomplete="current-password"/i);
  expect(html).not.toContain('name="bootstrap_secret"');
});

test("an expired session redirects to sign in", async () => {
  const replace = vi.fn();
  vi.stubGlobal("window", { location: { replace } });
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue(
        Response.json({ detail: "Authentication required" }, { status: 401 }),
      ),
  );
  await expect(ownerRequest("profile")).rejects.toThrow(
    "Authentication required",
  );
  expect(replace).toHaveBeenCalledWith("/login");
});

test("validation errors are presented without the submitted value", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue(
        Response.json({ errors: [{ code: "invalid" }] }, { status: 422 }),
      ),
  );
  await expect(ownerRequest("profile", { method: "PATCH" })).rejects.toThrow(
    "Check the submitted values.",
  );
});
