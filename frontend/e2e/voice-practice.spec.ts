import { expect, test } from "@playwright/test";
import type { VoiceAnswerEvaluation } from "../src/shared/types/knowledge";
import { registerCandidate } from "./helpers/auth";

test.use({ reducedMotion: "reduce" });

test("knowledge voice practice grades typed answers and a follow-up", async ({ page }) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));

  await registerCandidate(page, "voice");
  await page.goto("/app/#/knowledge");
  const topic = page.getByRole("treeitem", { name: /Indexing trong PostgreSQL/ });
  await topic.click();
  await expect(topic).toHaveAttribute("aria-selected", "true");

  const [voiceSession] = await Promise.all([
    page.waitForResponse((response) =>
      new URL(response.url()).pathname === "/api/v1/knowledge/topics/indexing/voice-session" &&
      response.request().method() === "GET",
    ),
    page.getByRole("button", { name: "Bắt đầu luyện giọng nói", exact: true }).click(),
  ]);
  expect(voiceSession.status()).toBe(200);
  await expect(page).toHaveURL(/\/app\/#\/practice\/voice\?topic=indexing$/);

  const answerBox = page.getByRole("textbox", {
    name: "Nhập câu trả lời bằng văn bản (hoặc bổ sung chi tiết kỹ thuật)",
    exact: true,
  });
  const submit = page.getByRole("button", { name: "Gửi câu trả lời văn bản", exact: true });
  const feedback = page.getByRole("complementary", { name: "Phản hồi và ghi chú" });
  await expect(answerBox).toBeEditable();

  const submitTypedAnswer = async (answer: string, isFollowUp: boolean) => {
    await answerBox.fill(answer);
    const [response] = await Promise.all([
      page.waitForResponse((res) =>
        new URL(res.url()).pathname === "/api/v1/knowledge/voice/evaluate" &&
        res.request().method() === "POST",
      ),
      submit.click(),
    ]);
    expect(response.status()).toBe(200);
    expect(response.request().postDataJSON()).toMatchObject({
      topicId: "indexing", transcript: answer, inputSource: "text", isFollowUp,
    });
    const result = (await response.json()) as VoiceAnswerEvaluation;
    expect(result.feedback.score).toBeGreaterThanOrEqual(0);
    expect(result.feedback.score).toBeLessThanOrEqual(10);
    await expect(page.getByText(`“${answer}”`, { exact: true })).toBeVisible();
    await expect(feedback.getByText(`${result.feedback.score}/10`, { exact: true })).toBeVisible();
    await expect(feedback.getByRole("progressbar", {
      name: "Điểm độ chính xác kỹ thuật", exact: true,
    })).toBeVisible();
    await expect(answerBox).toBeHidden();
    return result;
  };

  const answer = [
    "B-Tree trong PostgreSQL giữ khóa có thứ tự, gồm nút gốc, nút nhánh và nút lá.",
    "Tìm kiếm đi từ gốc xuống lá với chi phí O(log n), hỗ trợ so sánh bằng và truy vấn khoảng.",
    "Index lưu tham chiếu tới tuple; PostgreSQL kiểm tra visibility qua heap hoặc visibility map.",
    "Composite index (a, b) thường hiệu quả khi lọc theo a rồi b; selectivity thấp có thể khiến",
    "planner chọn sequential scan. Em dùng EXPLAIN ANALYZE để đối chiếu estimated/actual rows",
    "và thời gian thực thi. Thêm index tăng dung lượng và chi phí INSERT, UPDATE, DELETE.",
  ].join(" ");
  const first = await submitTypedAnswer(answer, false);
  expect(first.feedback.followUp).toBeTruthy();
  await expect(feedback.getByText("Câu hỏi đào sâu (Follow-up)", { exact: true })).toBeVisible();
  await expect(feedback.getByText(first.feedback.followUp, { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Trả lời câu đào sâu", exact: true }).click();
  await expect(page.getByRole("heading", {
    name: first.feedback.followUp, exact: true,
  })).toBeVisible();
  const followUpAnswer = [
    "Khi dữ liệu tăng 100 lần, em đo lại bằng EXPLAIN (ANALYZE, BUFFERS), kiểm tra selectivity,",
    "số trang đọc và chênh lệch estimated/actual rows; cập nhật thống kê bằng ANALYZE.",
    "Em chọn composite index theo điều kiện lọc và thứ tự cột; cân nhắc partial index cho tập",
    "dữ liệu truy vấn thường xuyên. Index tăng chi phí ghi và bộ nhớ nên cần benchmark tải thật,",
    "không thêm index cho mọi cột; có thể dùng keyset pagination thay OFFSET lớn.",
  ].join(" ");
  await submitTypedAnswer(followUpAnswer, true);
  await expect(feedback.getByText("Đã hoàn thành câu đào sâu", { exact: true })).toBeVisible();
  expect(pageErrors).toEqual([]);
});
