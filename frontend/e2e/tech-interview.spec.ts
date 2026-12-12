import { expect, test } from "@playwright/test";
import { getBackendHealth, registerCandidate, replaceMonacoCode } from "./helpers/auth";

test("technical interview preserves code, transcript, hints and independent BR2 grading", async ({ page, request }) => {
  test.setTimeout(120_000);
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));
  const responseFor = (method: string, path: string, code?: string) => page.waitForResponse((response) =>
    response.request().method() === method && new URL(response.url()).pathname === path &&
    (code === undefined || (response.request().postDataJSON() as { code?: string } | null)?.code === code),
    { timeout: 30_000 },
  );
  const answer = "Em dùng hash map lưu giá trị và chỉ số đã duyệt, tìm phần bù trước khi chèn. Thời gian O(n), bộ nhớ O(n); xử lý số âm và hai giá trị trùng nhau.";
  // Single-line O(n) solution avoids auto-indentation during the shared helper's insertText.
  const code = [
    "class Solution: twoSum = lambda self, nums, target: next(",
    "[i, j] for indices in [{value: j for j, value in enumerate(nums)}] ",
    "for i, value in enumerate(nums) ",
    "if (j := indices.get(target - value)) is not None and i != j)",
  ].join("");

  try {
    await registerCandidate(page, "tech");
    await page.goto("/app/#/interview/setup");
    await expect(page.locator('input[name="setup-session-type"][value="technical"]')).toBeChecked();
    await page.getByRole("radiogroup", { name: "Độ khó câu hỏi" }).getByRole("radio", { name: "Dễ", exact: true }).click();
    await page.getByRole("button", { name: "Kiểm tra micro", exact: true }).click();
    await expect(page.getByText("Micro sẵn sàng", { exact: true })).toBeVisible();
    const creating = responseFor("POST", "/api/v1/interviews/sessions");
    await page.getByRole("button", { name: "Bắt đầu phỏng vấn", exact: true }).click();
    const created = await creating;
    expect(created.status()).toBe(200);
    const session = (await created.json()) as { sessionId: string; problemId: string };
    expect(session.problemId).toBe("001");
    const sessionPath = `/api/v1/interviews/sessions/${session.sessionId}`;
    await expect(page).toHaveURL(/\/app\/#\/interview\/technical$/);

    await page.getByRole("textbox", { name: "Gửi lập luận think-aloud", exact: true }).fill(answer);
    const sending = responseFor("POST", `${sessionPath}/turns`);
    await page.getByRole("button", { name: "Gửi", exact: true }).click();
    expect((await sending).status()).toBe(200);
    await expect(page.getByText(answer, { exact: true })).toBeVisible();
    const hinting = responseFor("POST", `${sessionPath}/hint`);
    await page.getByRole("button", { name: /^Yêu cầu gợi ý/ }).click();
    expect((await hinting).status()).toBe(200);
    await expect(page.getByRole("button", { name: /^Yêu cầu gợi ý\s*\(1\)$/ })).toBeVisible();

    await page.getByLabel("Ngôn ngữ lập trình", { exact: true }).selectOption("python");
    const [saved] = await Promise.all([
      responseFor("PUT", `${sessionPath}/code`, code), replaceMonacoCode(page, code),
    ]);
    expect(saved.status()).toBe(200);
    await expect(page.getByText(/^Đã đồng bộ máy chủ/)).toBeVisible();
    await page.locator("header").getByRole("button", { name: "Kết thúc & lưu snapshot", exact: true }).click();
    const dialog = page.getByRole("dialog", { name: "Kết thúc phiên Technical sớm?", exact: true });
    await expect(dialog).toBeVisible();
    const finalizing = responseFor("POST", `${sessionPath}/finalize`);
    await dialog.getByRole("button", { name: "Kết thúc & lưu snapshot", exact: true }).click();
    const finalized = await finalizing;
    expect(finalized.status()).toBe(200);
    const { reportId } = (await finalized.json()) as { reportId: string };
    expect(reportId).toMatch(/^r-/);

    await expect(page).toHaveURL(/\/app\/#\/interview\/ended$/);
    await expect(page.getByRole("heading", { name: "Phiên phỏng vấn đã kết thúc", exact: true })).toBeVisible();
    await page.getByRole("tab", { name: /^Mã nguồn \(Read-only\)/ }).click();
    await expect(page.locator("pre.code-block")).toHaveText(code);
    await page.getByRole("tab", { name: /^Transcript/ }).click();
    await expect(page.getByText(answer, { exact: true })).toBeVisible();
    await expect(page.getByText("1 gợi ý", { exact: true })).toBeVisible();
    await expect(page.getByText("Gợi ý định hướng", { exact: true })).toBeVisible();
    await page.getByRole("link", { name: "Xem báo cáo năng lực", exact: true }).click();
    await expect(page).toHaveURL((url) => url.pathname === "/app/" && url.hash === `#/reports/${reportId}`);

    const health = await getBackendHealth(request);
    const dockerReady = Boolean(health.sandbox.docker && health.sandbox.images.python);
    const completed = page.getByRole("region", { name: "Thông tin phiên báo cáo", exact: true })
      .getByText("Hoàn tất", { exact: true });
    const regrade = page.getByRole("button", { name: "Chấm lại ngay", exact: true });
    if (dockerReady) {
      await expect(completed).toBeVisible({ timeout: 45_000 });
    } else {
      await expect(async () => {
        expect(await completed.isVisible() || await regrade.isVisible()).toBeTruthy();
      }).toPass({ timeout: 30_000 });
    }
    if (await completed.isVisible()) {
      const scores = page.getByRole("region", { name: "Điểm đánh giá", exact: true });
      for (const name of ["Tổng quan", "Tính đúng của mã", "Lập luận"]) {
        await expect(scores.getByRole("heading", { name, exact: true })).toBeVisible();
      }
      const evidence = page.getByRole("region", { name: "Bằng chứng từ phiên", exact: true });
      await expect(evidence.getByText(answer, { exact: true })).toBeVisible();
      await evidence.getByRole("tab", { name: "Snapshot mã", exact: true }).click();
      await expect(evidence.locator("pre code")).toHaveText(code);
    } else {
      // Pending reports render the BR2 explanation instead of the score region until graded.
      await expect(page.getByText("Báo cáo đang được chấm", { exact: true })).toBeVisible();
      await expect(page.getByText(/Điểm đúng đắn \(sandbox\) và điểm lập luận/)).toBeVisible();
      await expect(regrade).toBeVisible();
    }
  } finally {
    expect(pageErrors, "Browser must not emit pageerror").toEqual([]);
  }
});
