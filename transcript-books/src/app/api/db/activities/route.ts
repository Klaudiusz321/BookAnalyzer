import { NextResponse } from "next/server";
import { getActivities, insertActivity } from "@/lib/db";
import { v4 as uuidv4 } from "uuid";

export async function GET(req: Request) {
  const { searchParams } = new URL(req.url);
  const userId = searchParams.get("user_id");
  const limit = Number(searchParams.get("limit") || "20");

  if (!userId) {
    return NextResponse.json({ error: "user_id required" }, { status: 400 });
  }

  const activities = getActivities(userId, limit);
  return NextResponse.json(activities);
}

export async function POST(req: Request) {
  const body = await req.json();
  const { user_id, action, target, status, details } = body;

  if (!user_id || !action) {
    return NextResponse.json(
      { error: "user_id and action required" },
      { status: 400 }
    );
  }

  insertActivity({
    id: uuidv4(),
    user_id,
    action,
    target: target ?? null,
    status: status ?? null,
    details: details ?? null,
  });

  return NextResponse.json({ ok: true });
}
