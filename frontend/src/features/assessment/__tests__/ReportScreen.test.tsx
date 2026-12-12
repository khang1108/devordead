import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { EvaluationReport } from "@shared/types";
import { assessmentService } from "../assessment.service";
import ReportScreen from "../ReportScreen";

vi.mock("../assessment.service", () => ({
  assessmentService: { getReports: vi.fn(), getReportById: vi.fn() },
}));

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const summary: EvaluationReport = {
  id: "demo-report",
  type: "Technical Live Coding",
  duration: 25,
  date: "12/12/2026",
  status: "done",
  overall: 8.5,
};

let container: HTMLDivElement;
let root: Root;

async function render(path = "/reports") {
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/reports" element={<ReportScreen />} />
          <Route path="/reports/:id" element={<ReportScreen />} />
        </Routes>
      </MemoryRouter>,
    );
  });
}

describe("ReportScreen", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    container = document.createElement("div");
    document.body.append(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  it("links to interview setup when there are no reports", async () => {
    vi.mocked(assessmentService.getReports).mockResolvedValueOnce([]);
    await render();

    expect(container.textContent).toContain("Chưa có báo cáo năng lực nào");
    expect(container.querySelector('a[href="/interview/setup"]')?.textContent).toBe("Bắt đầu phỏng vấn mô phỏng");
    expect(assessmentService.getReportById).not.toHaveBeenCalled();
  });

  it("fetches and displays the selected report's full evaluation", async () => {
    vi.mocked(assessmentService.getReports).mockResolvedValueOnce([summary]);
    vi.mocked(assessmentService.getReportById).mockResolvedValueOnce({
      ...summary,
      reasoning: { score: 8, note: "Giải thích được độ phức tạp." },
    });
    await render("/reports/demo-report");

    expect(assessmentService.getReportById).toHaveBeenCalledExactlyOnceWith(
      "demo-report",
      expect.any(AbortSignal),
    );
    expect(container.querySelector('a[aria-current="page"]')?.getAttribute("href")).toBe("/reports/demo-report");
    expect(container.textContent).toContain("Hoàn tất");
    expect(container.textContent).toContain("Giải thích được độ phức tạp.");
  });

  it("shows the retry action when grading is pending with a reason", async () => {
    const pending: EvaluationReport = { ...summary, status: "pending", overall: null };
    vi.mocked(assessmentService.getReports).mockResolvedValueOnce([pending]);
    vi.mocked(assessmentService.getReportById).mockResolvedValueOnce({
      ...pending,
      evaluation: { pendingReason: "Dịch vụ chấm tạm bận." },
    });
    await render();

    expect(container.textContent).toContain("Báo cáo đang được chấm");
    expect(container.textContent).toContain("Dịch vụ chấm tạm bận.");
    expect(Array.from(container.querySelectorAll("button"), (button) => button.textContent)).toContain("Chấm lại ngay");
  });
});
