import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { InterviewSession } from "@shared/types";
import { useDeadlineCountdown } from "../useInterviewRuntime";

// BR1: the countdown follows the server deadline, never the (possibly wrong) client clock.

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let root: Root;
let container: HTMLDivElement;
let seen: number[];

function Probe({ session, fallbackSec }: { session: InterviewSession | null; fallbackSec: number }) {
  seen.push(useDeadlineCountdown(session, fallbackSec));
  return null;
}

function render(session: InterviewSession | null, fallbackSec = 60) {
  act(() => root.render(<Probe session={session} fallbackSec={fallbackSec} />));
}

const last = () => seen[seen.length - 1];

describe("useDeadlineCountdown (BR1)", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-12T10:00:00Z"));
    seen = [];
    container = document.createElement("div");
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    vi.useRealTimers();
  });

  it("corrects for a client clock that runs ahead of the server", () => {
    // Server says it is 09:55; the deadline is 10:25 => 30 minutes left, although the client shows 10:00.
    render({ deadlineAt: "2026-12-12T10:25:00Z", serverTime: "2026-12-12T09:55:00Z" } as InterviewSession);
    expect(last()).toBe(30 * 60);

    act(() => vi.advanceTimersByTime(10_000));
    expect(last()).toBe(30 * 60 - 10);
  });

  it("stops at zero once the deadline passes", () => {
    render({ deadlineAt: "2026-12-12T10:00:05Z", serverTime: "2026-12-12T10:00:00Z" } as InterviewSession);
    act(() => vi.advanceTimersByTime(60_000));
    expect(last()).toBe(0);
  });

  it("falls back to a local deadline without a backend session", () => {
    render(null, 90);
    expect(last()).toBe(90);
    act(() => vi.advanceTimersByTime(30_000));
    expect(last()).toBe(60);
  });
});
