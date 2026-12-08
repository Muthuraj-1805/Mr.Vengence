import { expect, test, type Page } from "@playwright/test";

test.describe.configure({ mode: "serial" });

const password = "initial test passphrase";
const changed = "changed test passphrase";

async function signIn(page: Page, secret: string) {
  await page.goto("/login");
  await page.getByLabel("Username").fill("owner");
  await page.getByLabel("Password", { exact: true }).fill(secret);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(
    page.getByRole("heading", { name: "Dashboard", exact: true }),
  ).toBeVisible();
}

test("owner setup, profile, settings, sessions and logout", async ({
  page,
  browser,
}) => {
  await page.goto("/settings");
  await expect(page).toHaveURL(/\/setup$/);
  const bootstrap = process.env.ALTER_TEST_BOOTSTRAP_SECRET;
  if (!bootstrap) throw new Error("Run the isolated Phase 1 test script");
  await page.getByLabel("Setup secret").fill(bootstrap);
  await page.getByLabel("Username").fill("owner");
  await page.getByLabel("Display name").fill("Initial Owner");
  await page.getByLabel("Password", { exact: true }).fill(password);
  await page.getByLabel("Confirm password").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await signIn(page, password);

  await page.getByRole("link", { name: "Owner profile" }).click();
  await page.getByLabel("Display name").fill("Updated Owner");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Changes saved.")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Display name")).toHaveValue("Updated Owner");

  await page.getByRole("link", { name: "Settings", exact: true }).click();
  await page.getByLabel("Theme").selectOption("contrast");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Changes saved.")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Theme")).toHaveValue("contrast");

  const other = await browser.newPage();
  await signIn(other, password);
  await page.getByRole("link", { name: "Security", exact: true }).click();
  await page
    .getByRole("button", { name: "Revoke session", exact: true })
    .click();
  await expect(
    page.locator("li").filter({ hasText: "Other session" }),
  ).toHaveCount(0);
  const revoked = await other.request.get("/api/owner/auth/me");
  expect(revoked.status()).toBe(401);
  await other.close();

  await page.getByLabel("Current password").fill(password);
  await page.getByLabel("New password", { exact: true }).fill(changed);
  await page.getByLabel("Confirm new password").fill(changed);
  await page.getByRole("button", { name: "Change password" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await signIn(page, changed);
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.goto("/security");
  await expect(page).toHaveURL(/\/login$/);
});

test("dashboard renders the live API payload", async ({ page }) => {
  const login = await page.request.post("/api/owner/auth/login", {
    headers: { origin: process.env.PLAYWRIGHT_BASE_URL ?? "http://web:3000" },
    data: { username: "owner", password: "changed test passphrase" },
  });
  expect(login.ok()).toBe(true);
  const response = page.waitForResponse(
    (result) => new URL(result.url()).pathname === "/api/status",
  );
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Dashboard" })).toBeVisible();
  const status = await response;
  expect(status.ok()).toBe(true);
  const { info, ready } = await status.json();
  expect(ready.services).toEqual({ database: true, redis: true });
  await expect(page.getByText("Connected", { exact: true })).toBeVisible();
  await expect(page.getByText(info.version, { exact: true })).toBeVisible();
  await expect(page.getByText(info.environment, { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(page).toHaveURL(/\/login$/);
});
