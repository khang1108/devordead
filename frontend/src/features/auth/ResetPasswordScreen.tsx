import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import Logo from "@shared/components/Logo";
import { getErrorMessage } from "@shared/services/apiClient";
import { Button, Callout, Card, Field } from "@shared/ui";
import { authService } from "./auth.service";
import "./LoginScreen.css";

/** UC01 · A3: đặt lại mật khẩu bằng liên kết dùng một lần. */
export default function ResetPasswordScreen() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const onSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Mật khẩu phải có ít nhất 8 ký tự.");
      return;
    }
    if (password !== confirm) {
      setError("Mật khẩu xác nhận không khớp.");
      return;
    }
    setBusy(true);
    try {
      const res = await authService.resetPassword(token, password);
      setDone(res.message ?? "Đã đặt lại mật khẩu.");
    } catch (err) {
      setError(getErrorMessage(err, "Không thể đặt lại mật khẩu."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="login-page">
      <main className="login-panel" id="main" style={{ gridColumn: "1 / -1" }}>
        <Card className="login-card">
          <div className="login-card__head">
            <Logo size={24} />
          </div>
          <h2 className="t-heading-m">Đặt lại mật khẩu</h2>
          {!token && (
            <Callout tone="danger" role="alert">
              Liên kết không hợp lệ. Hãy yêu cầu lại từ màn hình đăng nhập.
            </Callout>
          )}
          {error && (
            <Callout tone="danger" role="alert">
              {error}
            </Callout>
          )}
          {done ? (
            <div className="col stack-sm">
              <Callout tone="success">{done}</Callout>
              <Button onClick={() => navigate("/login")}>Về trang đăng nhập</Button>
            </div>
          ) : (
            <form className="col" onSubmit={(e) => void onSubmit(e)} noValidate>
              <Field
                label="Mật khẩu mới"
                type="password"
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Ít nhất 8 ký tự"
              />
              <Field
                label="Xác nhận mật khẩu"
                type="password"
                autoComplete="new-password"
                value={confirm}
                onChange={(e) => setConfirm(e.target.value)}
              />
              <Button type="submit" disabled={!token || busy}>
                {busy ? "Đang lưu…" : "Lưu mật khẩu mới"}
              </Button>
              <Link to="/login" className="login-link-btn">
                Quay lại đăng nhập
              </Link>
            </form>
          )}
        </Card>
      </main>
    </div>
  );
}
