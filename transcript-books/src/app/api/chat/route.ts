import { NextResponse } from "next/server";
import { getUserAndPlan } from "./plan";

export async function GET() {
  const { userId, plan } = await getUserAndPlan();
  return NextResponse.json({ authenticated: Boolean(userId), plan });
}

export async function POST(req: Request) {
  const { userId, plan } = await getUserAndPlan();

  if (!userId) {
    return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  }
  if (plan !== "premium") {
    return NextResponse.json(
      { error: "premium_required", message: "Buy premium to use chat." },
      { status: 402 }
    );
  }

  const body = await req.json().catch(() => ({}));
  const msg = typeof body?.message === "string" ? body.message : "";
  return NextResponse.json({ reply: `✅ Premium OK — echo: ${msg || "hello"}` });
}
