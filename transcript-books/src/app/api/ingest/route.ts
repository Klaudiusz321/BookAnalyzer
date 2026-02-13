import { NextRequest, NextResponse } from "next/server";

// Route segment config — disable body parser size limit for this route
export const runtime = "nodejs";

export async function POST(req: NextRequest) {
  try {
    const formData = await req.formData();
    const file = formData.get("file") as File | null;

    if (!file) {
      return NextResponse.json({ error: "No file provided" }, { status: 400 });
    }

    const title = (formData.get("title") as string) || file.name;
    const bytes = await file.arrayBuffer();
    const sizeKB = (bytes.byteLength / 1024).toFixed(1);

    // For local dev — return a stub summary so the UI works
    return NextResponse.json({
      book_id: null,
      job_id: `local-${Date.now()}`,
      status: "summary_ready",
      summary_text: `[Local dev] Received "${title}" (${sizeKB} KB). Connect a real backend (NEXT_PUBLIC_BACKEND) for actual PDF processing.`,
      section_summaries: [
        ["Section 1", "This is a placeholder summary for local development."],
        ["Section 2", "Set NEXT_PUBLIC_BACKEND to your real API to get actual summaries."],
      ],
    });
  } catch (err: any) {
    console.error("Local /api/ingest error:", err);
    return NextResponse.json(
      { error: err.message || "Upload failed" },
      { status: 500 }
    );
  }
}
