export const API = process.env.NEXT_PUBLIC_BACKEND || "";

export class ApiError extends Error {
  status: number;
  body?: unknown;
  constructor(message: string, status: number, body?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}
export type SummaryLike = {
  summary_text: string;
  section_summaries?: string[][] | string[];
};


/** ===== Typy odpowiedzi ===== */

// AUTH /ingest (tworzy rekord)
export type IngestResponse = {
  book_id: string | null;
  job_id: string;
  status: "summary_ready";
  summary_text: string;
  section_summaries: string[][] | string[];
};

// FREE /preview (bez rekordu)
export type PreviewResponse = {
  status: "summary_ready";
  summary_text: string;
  section_summaries?: string[][] | string[];
  title?: string;
  preview_limits?: Record<string, unknown>;
};

async function parseResponse(res: Response): Promise<any> {
  const text = await res.text();
  try { return text ? JSON.parse(text) : {}; } catch { return text; }
}

async function handle<T>(res: Response): Promise<T> {
  const data = await parseResponse(res);
  if (!res.ok) {
    const msg =
      (data && (data.detail || data.error)) ||
      (typeof data === "string" ? data : "") ||
      res.statusText || "Request failed";
    throw new ApiError(msg, res.status, data);
  }
  return data as T;
}

/** ===== AUTH: pełny ingest (plik) ===== */
export async function fetchBookSummary(
  file: File,
  token: string,
  opts?: { query?: string; signal?: AbortSignal }
) {
  const form = new FormData();
  form.append("file", file);
  if (opts?.query) form.append("query", opts.query);

  const res = await fetch(`${API}/ingest`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: form,
    signal: opts?.signal,
  });

  return handle<IngestResponse>(res);
}

/** ===== FREE: preview z pliku (bez tokena, inny endpoint) ===== */
// lib/api.ts
export async function fetchBookSummaryFreeUpload(file: File, opts?: { title?: string }) {
  const fd = new FormData();
  fd.append("file", file, file.name);          // <<< klucz MUSI być "file"
  if (opts?.title) fd.append("title", opts.title.slice(0, 180));

  const res = await fetch(`${API}/preview`, {
    method: "POST",
    body: fd,                                  // <<< NIE ustawiaj ręcznie Content-Type!
  });
  return handle<PreviewResponse>(res);
}


/** ===== FREE: preview z URL ===== */
export async function fetchPreviewFromUrl(
  url: string,
  opts?: { signal?: AbortSignal }
) {
  const res = await fetch(`${API}/preview`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ url }),
    signal: opts?.signal,
  });

  return handle<PreviewResponse>(res);
}

/** ===== FREE: preview z wklejonego tekstu ===== */
export async function fetchPreviewFromPaste(
  text: string,
  opts?: { title?: string; signal?: AbortSignal }
) {
  const payload = {
    text,
    title: (opts?.title || "Pasted excerpt").slice(0, 180),
  };

  const res = await fetch(`${API}/preview`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(payload),
    signal: opts?.signal,
  });

  return handle<PreviewResponse>(res);
}