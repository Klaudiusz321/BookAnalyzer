// app/app/chat/page.tsx
"use client";
import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useAuth } from "@/app/auth/Auth/AuthProvider";
import { useUserBooks } from "@/app/api/chat/useUserBooks";
import { useBookChapters } from "@/app/api/chat/useBookChapter";
import Chat from "./components/Chat";
import AnalyzerSidebar from "./components/AnalyzerSidebar";

const API_URL = process.env.NEXT_PUBLIC_BACKEND!;

export default function ChatPage() {
  const { token } = useAuth();
  const params = useSearchParams();

  const { books, loading: loadingBooks } = useUserBooks(token ?? undefined);
  const [selectedBookId, setSelectedBookId] = useState<string | undefined>();

  useEffect(() => {
    const urlBookId = params.get("book_id") ?? params.get("book") ?? "";
    if (urlBookId) setSelectedBookId(urlBookId);
  }, [params]);

  const { data, loading, error } = useBookChapters(selectedBookId, token ?? undefined);

  const [awaiting, setAwaiting] = useState(false);
  async function askChat(query: string) {
    if (!selectedBookId || !token) return;
    setAwaiting(true);
    try {
      const res = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,   // << ważne
        },
        body: JSON.stringify({
          book_id: selectedBookId,
          query,
          top_k: 30,
          neighbors: 1,
          expand_with_keywords: true,
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}: ${await res.text()}`);
      return await res.json();
    } finally {
      setAwaiting(false);
    }
  }

  return (
    <section className="min-h-screen">
      <div className="mx-auto max-w-7xl px-6 py-8">
        <div className="grid grid-cols-1 md:grid-cols-[1fr_380px] gap-8 items-start">
          <div className="min-h-[calc(100vh-10rem)] flex">
            <Chat /* onSend={askChat} loading={awaiting} */ height="calc(100vh - 10rem)" className="shadow-2xl flex-1" />
          </div>
          <div className="md:sticky md:top-6">
            <AnalyzerSidebar
              books={books}
              loadingBooks={loadingBooks}
              selectedBookId={selectedBookId}
              onSelectBook={setSelectedBookId}
              docTitle={data?.docTitle}
              pagesCount={data?.pagesCount}
              chapters={data?.chapters || []}
              loading={loading}
              error={error}
              onJumpTo={(ref) => ref.page && console.log("Jump to page:", ref.page)}
            />
          </div>
        </div>
      </div>
    </section>
  );
}
