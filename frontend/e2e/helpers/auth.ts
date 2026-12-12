import { expect, type APIRequestContext, type Page } from "@playwright/test";

export const BACKEND_URL = process.env.E2E_API_URL ?? "http://127.0.0.1:8000";

export interface BackendHealth {
  status: string;
  service?: string;
  llm?: {
    enabled: boolean;
    provider?: string | null;
  };
  stt?: {
    enabled: boolean;
    provider?: string;
  };
  sandbox: {
    docker: boolean;
    detail?: string;
    images: Record<string, boolean>;
  };
}

export async function getBackendHealth(
  request: APIRequestContext,
): Promise<BackendHealth> {
  const res = await request.get(`${BACKEND_URL}/health`);
  expect(res.ok()).toBeTruthy();
  return (await res.json()) as BackendHealth;
}

export async function registerCandidate(
  page: Page,
  tag: string,
): Promise<{ email: string; password: string }> {
  const suffix = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  const email = `e2e-${tag}-${suffix}@devordead.test`;
  const password = "DevOrDead123!";

  await page.goto("/app/#/login");
  await page.getByRole("tab", { name: "Đăng ký", exact: true }).click();
  await page.getByLabel("Email", { exact: true }).fill(email);
  await page.getByLabel("Mật khẩu", { exact: true }).fill(password);
  await page.getByLabel("Xác nhận mật khẩu", { exact: true }).fill(password);

  await Promise.all([
    page.waitForResponse(
      (res) =>
        res.url().includes("/api/v1/auth/register") &&
        res.request().method() === "POST" &&
        res.status() === 201,
    ),
    page.getByRole("button", { name: "Tạo tài khoản", exact: true }).click(),
  ]);

  await expect(page).toHaveURL(/#\/profile$/);
  return { email, password };
}

export async function replaceMonacoCode(page: Page, code: string): Promise<void> {
  const viewLines = page.locator(".monaco-editor .view-lines").first();
  await expect(viewLines).toBeVisible();
  await page.evaluate(async (text) => {
    await navigator.clipboard.writeText(text);
  }, code);
  await viewLines.click({ position: { x: 24, y: 12 } });
  await page.keyboard.press("ControlOrMeta+A");
  await page.keyboard.press("ControlOrMeta+V");
}
