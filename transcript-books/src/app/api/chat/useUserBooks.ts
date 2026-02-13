// app/api/chat/useUserBooks.ts
"use client";

import { useEffect, useState } from "react";

export function useUserBooks(authToken?: string) {
  const [books, setBooks] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!authToken) return;
    setLoading(true);
    fetch(`${process.env.NEXT_PUBLIC_BACKEND}/books`, {
      headers: {
        Authorization: `Bearer ${authToken}`,
        Accept: "application/json",
      },
    })
      .then(async (res) => {
        if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
        return res.json();
      })
      .then((data) => setBooks(data.items || []))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [authToken]);

  return { books, loading, error };
}
