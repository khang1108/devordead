import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { AuthSession } from "@shared/types";
import { authService } from "../auth.service";
import LoginScreen from "../LoginScreen";

vi.mock("../auth.service", () => ({
  authService: { login: vi.fn() },
}));

// The decorative hero needs WebGL. The form and its routing run as usual.
vi.mock("../ThreeHeroScene", () => ({ default: () => null }));

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const session: AuthSession = {
  accessToken: "test-token",
  tokenType: "Bearer",
  user: {
    id: "candidate-1",
    name: "Ứng viên Demo",
    initials: "UD",
    subtitle: "",
    email: "candidate@example.test",
    accountRole: "candidate",
    role: "Backend",
    level: "Fresher",
    streakDays: 0,
  },
};

let container: HTMLDivElement;
let root: Root;

function enter(name: "email" | "password", value: string) {
  const input = container.querySelector<HTMLInputElement>(`input[name="${name}"]`)!;
  const setValue = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")!.set!;
  act(() => {
    setValue.call(input, value);
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
}

async function submit() {
  const form = container.querySelector("form")!;
  await act(async () => {
    form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
}

describe("LoginScreen", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    container = document.createElement("div");
    document.body.append(container);
    root = createRoot(container);
    act(() => {
      root.render(
        <MemoryRouter initialEntries={["/login"]}>
          <Routes>
            <Route path="/login" element={<LoginScreen />} />
            <Route path="/dashboard" element={<h1>Trang tổng quan</h1>} />
          </Routes>
        </MemoryRouter>,
      );
    });
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  it("shows inline validation errors without submitting an invalid form", async () => {
    enter("email", "invalid-email");
    enter("password", "short");
    await submit();

    expect(container.textContent).toContain("Email chưa đúng định dạng.");
    expect(container.textContent).toContain("Mật khẩu phải có ít nhất 8 ký tự.");
    expect(authService.login).not.toHaveBeenCalled();
  });

  it("submits the normalized email and takes the candidate to the dashboard", async () => {
    vi.mocked(authService.login).mockResolvedValueOnce(session);
    enter("email", "CANDIDATE@EXAMPLE.TEST");
    enter("password", "demo-password");
    await submit();

    expect(authService.login).toHaveBeenCalledExactlyOnceWith({
      email: "candidate@example.test",
      password: "demo-password",
    });
    expect(container.querySelector("h1")?.textContent).toBe("Trang tổng quan");
  });

  it("shows the server's login error and re-enables the submit button", async () => {
    vi.mocked(authService.login).mockRejectedValueOnce(new Error("Email hoặc mật khẩu không đúng."));
    enter("email", "candidate@example.test");
    enter("password", "incorrect-password");
    await submit();

    expect(container.textContent).toContain("Email hoặc mật khẩu không đúng.");
    expect(container.querySelector<HTMLButtonElement>('button[type="submit"]')?.disabled).toBe(false);
  });
});
