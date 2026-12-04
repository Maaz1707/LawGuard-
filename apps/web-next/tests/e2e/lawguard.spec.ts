import { expect, test } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";

const email = process.env.LAWGUARD_E2E_EMAIL || "";
const password = process.env.LAWGUARD_E2E_PASSWORD || "";

async function signIn(page: import("@playwright/test").Page) {
  if (!email || !password) throw new Error("Set LAWGUARD_E2E_EMAIL and LAWGUARD_E2E_PASSWORD for a locally provisioned test account.");
  await page.goto("/login");
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await expect(page).toHaveURL(/\/workspace$/);
}

test("public product page is polished and accessible", async ({ page }) => {
  const consoleErrors: string[] = [];
  page.on("console", (message) => { if (message.type() === "error") consoleErrors.push(message.text()); });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Understand which laws may be relevant/ })).toBeVisible();
  await expect(page.getByText("From your account to practical next steps.")).toBeVisible();
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations.filter((item) => ["serious", "critical"].includes(item.impact || ""))).toEqual([]);
  expect(consoleErrors).toEqual([]);
  await page.screenshot({ path: "../../reports/screenshots/landing-desktop.png", fullPage: true });
});

test("complete user journey uses genuine inference, clarification, download and saved case", async ({ page }) => {
  const consoleErrors: string[] = [];
  const failedRequests: string[] = [];
  page.on("console", (message) => { if (message.type() === "error") consoleErrors.push(message.text()); });
  page.on("requestfailed", (request) => failedRequests.push(`${request.method()} ${request.url()} ${request.failure()?.errorText}`));
  await signIn(page);
  await expect(page.getByRole("heading", { name: "What would you like to do?" })).toBeVisible();
  await page.getByRole("link", { name: "New analysis" }).click();
  await page.getByRole("button", { name: "Missing-details example" }).click();
  await expect(page.getByLabel("Case name")).toHaveValue(/SYNTHETIC DEMO/);
  await page.getByRole("button", { name: "Analyse situation" }).click();
  await expect(page.getByRole("heading", { name: "IPC provisions suggested for review" })).toBeVisible({ timeout: 45_000 });
  await expect(page.getByText(/Punishment for criminal intimidation/i)).toBeVisible();
  await expect(page.getByText("No legally reviewed BNS recommendation is available in the current verified system state.")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Help LawGuard understand the situation" })).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download summary" }).click();
  expect((await download).suggestedFilename()).toMatch(/^lawguard-.*-summary\.txt$/);
  await page.screenshot({ path: "../../reports/screenshots/analysis-results-desktop.png", fullPage: true });
  const answers = page.getByPlaceholder("Enter the information if known");
  await answers.first().fill("15 June 2024");
  if (await answers.count() > 1) await answers.nth(1).fill("At Mumbai");
  await page.getByRole("button", { name: "Save answers and update assessment" }).click();
  await expect(page.getByText("Your answers were saved and the assessment was updated.")).toBeVisible({ timeout: 45_000 });
  await page.getByRole("button", { name: "Submit for expert review" }).click();
  await expect(page.getByText("Assessment submitted to the authorised expert review queue.")).toBeVisible();
  await page.getByRole("link", { name: "View saved case" }).click();
  await expect(page.getByRole("heading", { name: "Saved case assessments" })).toBeVisible();
  expect(consoleErrors).toEqual([]);
  expect(failedRequests).toEqual([]);
});

test("law search and help are functional", async ({ page }) => {
  await signIn(page);
  await page.getByRole("navigation", { name: "Workspace navigation" }).getByRole("link", { name: "Explore laws" }).click();
  await page.getByLabel("Search legal sources").fill("criminal intimidation");
  const responsePromise = page.waitForResponse((response) => response.url().includes("/api/v3/retrieval/search"));
  await page.getByRole("button", { name: "Search" }).click();
  expect((await responsePromise).ok()).toBeTruthy();
  await expect(page.getByRole("heading", { name: /IPC section 506|BNS section 351/ }).first()).toBeVisible();
  await page.getByRole("navigation", { name: "Workspace navigation" }).getByRole("link", { name: "Help" }).click();
  await expect(page.getByRole("heading", { name: "How to use LawGuard safely" })).toBeVisible();
});

test("mobile navigation and analysis form are usable", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await signIn(page);
  await page.getByRole("button", { name: "Toggle navigation" }).click();
  await page.getByRole("link", { name: "New analysis" }).click();
  await expect(page.getByText("Your assessment will appear here")).toBeVisible();
  await expect(page.getByRole("button", { name: "Analyse situation" })).toBeVisible();
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations.filter((item) => ["serious", "critical"].includes(item.impact || ""))).toEqual([]);
  await page.screenshot({ path: "../../reports/screenshots/analysis-mobile.png", fullPage: true });
});

test("authorised expert workspaces still use live APIs", async ({ page }) => {
  const failedRequests: string[] = [];
  page.on("requestfailed", (request) => { if (request.failure()?.errorText !== "net::ERR_ABORTED") failedRequests.push(request.url()); });
  await signIn(page);
  for (const [path, heading, apiPath] of [["reviews", "Human review portal", "/api/v3/cases"], ["mapping-review", "Mapping review workspace", "/api/v3/mappings/candidates"], ["rules", "Statutory rule workspace", "/api/v3/rules"], ["benchmark", "Benchmark annotation queue", "/api/v3/benchmark"], ["admin", "Administration", "/api/v3/admin/users"]]) {
    const [response] = await Promise.all([page.waitForResponse((item) => item.url().includes(apiPath)), page.goto(`/workspace/${path}`)]);
    expect(response.ok()).toBeTruthy();
    await expect(page.getByRole("heading", { name: heading })).toBeVisible();
  }
  expect(failedRequests).toEqual([]);
});
