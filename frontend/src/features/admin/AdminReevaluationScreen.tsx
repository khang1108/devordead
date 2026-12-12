import { useCallback, useEffect, useState } from "react";
import { Badge, Button, Card, EmptyState, ErrorBanner, Field, PageHeader, RuleTag, Segmented, Skeleton } from "@shared/ui";
import { getErrorMessage } from "@shared/services/apiClient";
import { adminService, type AdminReevaluation, type ReevaluationStatus } from "./admin.service";

type Filter = ReevaluationStatus | "all";

const STATUS_META: Record<ReevaluationStatus, { label: string; tone: "warning" | "success" | "danger" }> = {
  pending: { label: "Đang chờ", tone: "warning" },
  accepted: { label: "Đã chấp nhận", tone: "success" },
  rejected: { label: "Đã từ chối", tone: "danger" },
};

interface DraftDecision {
  resolution: string;
  newScore: string;
  error?: string;
  busy?: boolean;
}

/** UC16: quản trị viên xem xét yêu cầu đánh giá lại; mỗi yêu cầu chỉ được chốt một lần. */
export default function AdminReevaluationScreen() {
  const [filter, setFilter] = useState<Filter>("pending");
  const [items, setItems] = useState<AdminReevaluation[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<Record<string, DraftDecision>>({});

  const load = useCallback(
    (signal?: AbortSignal) => {
      setError(null);
      setItems(null);
      adminService
        .listReevaluations(filter, signal)
        .then(setItems)
        .catch((err: unknown) => {
          if (!signal?.aborted) setError(getErrorMessage(err, "Không tải được danh sách yêu cầu."));
        });
    },
    [filter],
  );

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  const draftOf = (id: string): DraftDecision => drafts[id] ?? { resolution: "", newScore: "" };
  const patchDraft = (id: string, patch: Partial<DraftDecision>) =>
    setDrafts((prev) => ({ ...prev, [id]: { ...draftOf(id), ...patch } }));

  const decide = async (item: AdminReevaluation, decision: "accepted" | "rejected") => {
    const d = draftOf(item.id);
    if (!d.resolution.trim()) {
      patchDraft(item.id, { error: "Ghi rõ lý do quyết định." });
      return;
    }
    const score = Number(d.newScore);
    if (decision === "accepted" && (d.newScore.trim() === "" || Number.isNaN(score) || score < 0 || score > 10)) {
      patchDraft(item.id, { error: "Nhập điểm mới trong khoảng 0–10." });
      return;
    }
    patchDraft(item.id, { busy: true, error: undefined });
    try {
      await adminService.resolveReevaluation(item.id, {
        decision,
        resolution: d.resolution.trim(),
        newScore: decision === "accepted" ? score : null,
      });
      load();
    } catch (err) {
      patchDraft(item.id, { busy: false, error: getErrorMessage(err, "Không lưu được quyết định.") });
    }
  };

  return (
    <div className="page">
      <PageHeader
        eyebrow={<RuleTag code="UC16">Đánh giá lại</RuleTag>}
        title="Yêu cầu chấm lại"
        subtitle="Đối chiếu bằng chứng trong báo cáo với lý do của ứng viên. Điểm cũ được giữ lại để tra cứu."
        actions={
          <Segmented<Filter>
            value={filter}
            onChange={setFilter}
            options={[
              { value: "pending", label: "Đang chờ" },
              { value: "accepted", label: "Chấp nhận" },
              { value: "rejected", label: "Từ chối" },
              { value: "all", label: "Tất cả" },
            ]}
            label="Lọc trạng thái"
          />
        }
      />

      {error && <ErrorBanner message={error} onRetry={() => load()} />}
      {!items && !error && <Skeleton height={120} />}
      {items && items.length === 0 && (
        <EmptyState title="Không có yêu cầu nào" description="Các yêu cầu chấm lại của ứng viên sẽ xuất hiện ở đây." />
      )}

      <div className="col stack-md">
        {items?.map((item) => {
          const d = draftOf(item.id);
          const meta = STATUS_META[item.status];
          return (
            <Card key={item.id}>
              <div className="row" style={{ justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
                <div className="col stack-sm">
                  <p className="t-strong">
                    {item.competencyName ?? item.competencyId} · {item.candidate}
                  </p>
                  <p className="t-body-s c-ink2">
                    {item.reportType} · báo cáo {item.reportId} · gửi lúc {new Date(item.submittedAt).toLocaleString("vi-VN")}
                  </p>
                </div>
                <Badge tone={meta.tone} dot>
                  {meta.label}
                </Badge>
              </div>
              <dl className="col stack-sm" style={{ marginTop: 12 }}>
                <div>
                  <dt className="t-body-s c-ink2">Điểm hiện tại</dt>
                  <dd className="t-strong">{item.currentScore ?? "Chưa đủ dữ liệu"}</dd>
                </div>
                <div>
                  <dt className="t-body-s c-ink2">Bằng chứng của AI</dt>
                  <dd>{item.evidence ?? "—"}</dd>
                </div>
                <div>
                  <dt className="t-body-s c-ink2">Lý do của ứng viên</dt>
                  <dd>{item.reason}</dd>
                </div>
                {item.status !== "pending" && (
                  <div>
                    <dt className="t-body-s c-ink2">Quyết định</dt>
                    <dd>
                      {item.resolution}
                      {item.newScore != null ? ` · điểm mới ${item.newScore}` : ""}
                    </dd>
                  </div>
                )}
              </dl>
              {item.status === "pending" && (
                <div className="col stack-sm" style={{ marginTop: 12 }}>
                  <Field
                    label="Lý do quyết định"
                    multiline
                    rows={2}
                    value={d.resolution}
                    onChange={(e) => patchDraft(item.id, { resolution: e.target.value, error: undefined })}
                  />
                  <Field
                    label="Điểm mới (khi chấp nhận)"
                    type="number"
                    min={0}
                    max={10}
                    step={0.1}
                    value={d.newScore}
                    onChange={(e) => patchDraft(item.id, { newScore: e.target.value, error: undefined })}
                    error={d.error}
                  />
                  <div className="row" style={{ gap: 8 }}>
                    <Button size="sm" disabled={d.busy} onClick={() => void decide(item, "accepted")}>
                      Chấp nhận & cập nhật điểm
                    </Button>
                    <Button size="sm" variant="secondary" disabled={d.busy} onClick={() => void decide(item, "rejected")}>
                      Từ chối
                    </Button>
                  </div>
                </div>
              )}
            </Card>
          );
        })}
      </div>
    </div>
  );
}
