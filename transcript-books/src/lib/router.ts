// app/api/chat/route.ts
import { NextResponse } from "next/server";
import { openai } from "@/lib/openai";

export async function POST(req: Request) {
  const { messages } = await req.json(); // [{role, content}]
  const completion = await openai.chat.completions.create({
    model: "gpt-4o-mini",
    messages,
    temperature: 0.2,
  });
  return NextResponse.json({ reply: completion.choices[0]?.message?.content ?? "" });
}
