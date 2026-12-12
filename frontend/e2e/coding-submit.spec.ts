import { expect, test } from "@playwright/test";
import { getBackendHealth, registerCandidate, replaceMonacoCode } from "./helpers/auth";

const code = `class Solution:
    def twoSum(self, nums, target):
        seen = {}
        for index, value in enumerate(nums):
            complement = target - value
            if complement in seen:
                return [seen[complement], index]
            seen[value] = index
        return []`;

test("nộp Two Sum qua backend thật, không fallback khi thiếu Docker", async ({ page, request }) => {
  test.setTimeout(300_000);
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));

  try {
    const health = await getBackendHealth(request);
    const dockerReady = Boolean(health.sandbox.docker && health.sandbox.images.python);
    await registerCandidate(page, "coding");
    await page.goto("/app/#/problems");
    await page.getByRole("searchbox", { name: "Tìm theo tên hoặc mã bài" }).fill("Two Sum");
    const problemRow = page.locator('a[href="#/problems/001"]');
    await expect(problemRow).toContainText("Two Sum");
    await problemRow.click();
    await expect(page).toHaveURL(/#\/problems\/001$/);
    await expect(page.getByRole("heading", { name: /001\.\s*Two Sum/ })).toBeVisible();

    const editorPane = page.getByRole("region", { name: "Trình soạn thảo mã nguồn", exact: true });
    await expect(editorPane.locator(".monaco-editor .view-lines")).toBeVisible();
    await page.getByLabel("Ngôn ngữ lập trình", { exact: true }).selectOption("python");
    await replaceMonacoCode(page, code);
    const readEditorCode = async () =>
      (await editorPane.locator(".view-lines").innerText()).replace(/\s+/g, "");
    await expect.poll(readEditorCode).toBe(code.replace(/\s+/g, ""));

    const actions = page.getByRole("group", { name: "Chạy thử và nộp bài", exact: true });
    const results = page.getByRole("region", { name: "Bảng kiểm thử và kết quả Sandbox" });
    for (const mode of ["run", "submit"] as const) {
      const label = mode === "run" ? "Run" : "Submit";
      const [response] = await Promise.all([
        page.waitForResponse(
          (res) =>
            new URL(res.url()).pathname === `/api/v1/problems/001/${mode}` &&
            res.request().method() === "POST",
          { timeout: 120_000 },
        ),
        actions.getByRole("button", { name: label, exact: true }).click(),
      ]);
      expect(response.request().postDataJSON()).toEqual({ language: "python", code });
      expect(response.status()).toBe(dockerReady ? 200 : 503);
      await expect(page.getByRole("tab", { name: "Kết quả Sandbox", exact: true }))
        .toHaveAttribute("aria-selected", "true");

      if (dockerReady) {
        const summary = mode === "run" ? "2 / 2 đạt" : "Accepted";
        await expect(results.getByText(summary, { exact: true })).toBeVisible();
        const tests = results.getByRole("list", { name: "Chi tiết từng test case" });
        await expect(tests.getByText("Passed", { exact: true })).toHaveCount(mode === "run" ? 2 : 5);
        await expect(results.getByRole("alert")).toHaveCount(0);
      } else {
        await expect(results.getByRole("alert"))
          .toContainText("Sandbox chấm tự động chưa phản hồi");
        await expect(editorPane.locator(".monaco-editor .view-lines")).toBeVisible();
        await expect.poll(readEditorCode).toBe(code.replace(/\s+/g, ""));
      }
      await expect(actions.getByRole("button", { name: label, exact: true })).toBeEnabled();
    }

    if (dockerReady) {
      await page.goto("/app/#/problems");
      await expect(page.locator('a[href="#/problems/001"]')).toContainText("Đã giải");
    }
  } finally {
    expect.soft(pageErrors, "Không được có lỗi JavaScript trên trang").toEqual([]);
  }
});
