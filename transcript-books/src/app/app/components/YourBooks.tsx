"use client";
import { useEffect } from "react";
import { useUserBooks } from "@/app/api/chat/useUserBooks";
import { useAuth } from "@/app/auth/Auth/AuthProvider";

export default function YourBooks() {
  const { loading: authLoading, token } = useAuth();
  const { books, loading, error } = useUserBooks(token ?? undefined);

  useEffect(() => {
    if (!token && !authLoading) console.warn("Brak Authorization token (AUTH_TOKEN).");
  }, [token, authLoading]);

  if (authLoading) return <div className="text-white/60">Checking session…</div>;

  return (
    <div className="max-w-6xl mx-auto mb-16">
      <div className="flex items-end justify-between mb-4">
        <h2 className="text-2xl font-bold bg-gradient-to-r from-white to-yellow-200 bg-clip-text text-transparent">
          Your analyzed books
        </h2>
      </div>

      {error && (
        <div className="mb-4 rounded-xl border-2 border-red-500/30 bg-red-500/10 p-3 text-sm text-red-200">
          {error}
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-28 rounded-2xl border-2 border-white/10 bg-white/5 animate-pulse" />
          ))}
        </div>
      ) : (books?.length ?? 0) === 0 ? (
        <p className="text-white/60">No analyzed books yet.</p>
      ) : (
        <ul className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {books.map((b: any) => (
            <li
              key={b.id}
              className="rounded-2xl border-2 border-white/15 bg-white/5 p-4 hover:border-yellow-400/40 transition-all"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-semibold text-white/90 truncate">{b.title || "Untitled"}</p>
                  <p className="text-xs text-white/50">
                    {b.pages ? `${b.pages} pages` : "—"} · {b.chunks_count || 0} chunks
                  </p>
                  {b.has_summary && (
                    <p className="text-[11px] text-green-300/80 mt-1">summary ✓</p>
                  )}
                </div>
                <span className="text-[11px] text-white/40">
                  {b.last_job_status || b.status || "—"}
                </span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
