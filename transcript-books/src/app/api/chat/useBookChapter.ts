"use client";
import { useEffect, useState, useCallback } from "react";

export type Chapter = {
  id: string;
  title: string;
  page?: number;
  startTime?: number;
};

type ChaptersResponse = {
  docTitle: string;
  pagesCount?: number;
  chapters: Chapter[];
};

function apiBase(): string {
  const base =
    process.env.NEXT_PUBLIC_BACKEND ?? process.env.NEXT_PUBLIC_API_URL ?? "";
  if (!base) {
    console.error("Missing NEXT_PUBLIC_BACKEND / NEXT_PUBLIC_API_URL");
  }
  return base;
}

function withBearer(t?: string) {
  if (!t) return undefined;
  return t.startsWith("Bearer ") ? t : `Bearer ${t}`;
}

export function useBookChapters(bookId?: string, authToken?: string) {
  const [data, setData] = useState<ChaptersResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(!!bookId);
  const [error, setError] = useState<string | null>(null);

  const fetchChapters = useCallback(async () => {
    if (!bookId) return;

    const BASE = apiBase();
    if (!BASE) {
      setError("API base URL not configured");
      return;
    }

    setLoading(true);
    setError(null);
    try {
      // Jeśli w app.py podpiąłeś router z prefixem /my, ZMIEŃ tu na `/my/chapters`
      const url = `${BASE}/chapters?book_id=${encodeURIComponent(bookId)}`;
      const res = await fetch(url, {
        headers: {
          Accept: "application/json",
          ...(withBearer(authToken) ? { Authorization: withBearer(authToken)! } : {}),
        },
        cache: "no-store",
      });

      if (!res.ok) {
        const t = await res.text();
        throw new Error(`HTTP ${res.status}: ${t}`);
      }
      const json = (await res.json()) as ChaptersResponse;
      json.chapters = Array.isArray(json.chapters) ? json.chapters : [];
      setData(json);
    } catch (e: any) {
      setError(e?.message || "Failed to load chapters");
    } finally {
      setLoading(false);
    }
  }, [bookId, authToken]);

  useEffect(() => {
    fetchChapters();
  }, [fetchChapters]);

  return { data, loading, error, reload: fetchChapters };
}
