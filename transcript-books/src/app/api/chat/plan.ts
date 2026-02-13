// app/api/chat/plan.ts  — local SQLite version
import { getDb, getUserPlan } from "@/lib/db";
import { headers } from "next/headers";

export type Plan = "free" | "premium";

export async function getUserAndPlan(): Promise<{ userId: string | null; plan: Plan }> {
  const hdrs = await headers();
  const authHeader = hdrs.get("authorization") || hdrs.get("Authorization");

  // In local mode we always use the dev user
  const userId = "local-dev-user";

  // If no auth header at all, treat as anonymous
  if (!authHeader) {
    return { userId: null, plan: "free" };
  }

  const db = getDb();
  const user = db.prepare("SELECT id FROM users WHERE id = ?").get(userId) as
    | { id: string }
    | undefined;

  if (!user) {
    return { userId: null, plan: "free" };
  }

  const plan = getUserPlan(userId);
  return { userId: user.id, plan };
}
