"use client";

export type ActivityAction =
  | "upload"
  | "analysis_start"
  | "analysis_done"
  | "chat";

type LogInput = {
  action: ActivityAction;
  target?: string;
  status?: string;
  details?: Record<string, unknown>;
};

/** Zapisz aktywność — wysyła request do lokalnego API SQLite. */
export async function logActivity(input: LogInput) {
  try {
    const userId =
      typeof window !== "undefined"
        ? localStorage.getItem("AUTH_USER_ID")
        : null;

    if (!userId) {
      console.warn("logActivity: no user (skipping)");
      return;
    }

    await fetch("/api/db/activities", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        user_id: userId,
        action: input.action,
        target: input.target ?? null,
        status: input.status ?? null,
        details: input.details ?? null,
      }),
    });
  } catch (err) {
    console.error("logActivity error:", err);
  }
}
