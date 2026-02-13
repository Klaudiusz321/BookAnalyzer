// app/api/chat/useBookSummary.ts
"use client";
import { useEffect, useState } from "react";

export function useBookSummary(bookId?: string, accessToken?: string) {
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(!!bookId);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!bookId || !accessToken) return;
    setLoading(true);
    setError(null);
    fetch(`${process.env.NEXT_PUBLIC_BACKEND}/books/${encodeURIComponent(bookId)}/summary`, {
      headers: {
        Authorization: `Bearer ${accessToken}`,
        Accept: "application/json",
      },
      cache: "no-store",
    })
      .then(async (res) => {
        if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
        return res.json();
      })
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [bookId, accessToken]);

  return { data, loading, error };
}
