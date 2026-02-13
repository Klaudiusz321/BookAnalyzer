"use client";

import { BookOpen, FileText, Search, Hash, AlertTriangle } from "lucide-react";
import { useMemo, useState } from "react";

export type Chapter = {
  id: string;
  title: string;
  page?: number;
  startTime?: number;
};

export type BookItem = {
  id: string;
  title: string;
  pages?: number;
  chunks_count?: number;
};



interface AnalyzerSidebarProps {
  // --- NOWE: wybór książki ---
  books?: BookItem[];
  loadingBooks?: boolean;
  selectedBookId?: string;
  onSelectBook?: (bookId: string) => void;

  // --- Dotychczasowe: informacje / rozdziały wybranej książki ---
  docTitle?: string;
  docSubtitle?: string;
  pagesCount?: number;
  chapters?: Chapter[];
  activeChapterId?: string;
  onJumpTo?: (ref: { page?: number; chapterId?: string; startTime?: number }) => void;

  className?: string;
  loading?: boolean;          // loading rozdziałów
  error?: string | null;
}

export default function AnalyzerSidebar({
  // książki
  books = [],
  loadingBooks = false,
  selectedBookId,
  onSelectBook = () => {},

  // rozdziały aktualnie wybranej książki
  docTitle,
  docSubtitle,
  pagesCount,
  chapters = [],
  activeChapterId,
  onJumpTo = () => {},

  className = "",
  loading = false,
  error = null,
}: AnalyzerSidebarProps) {
  // dwa osobne pola wyszukiwania – książki vs rozdziały
  const [qBooks, setQBooks] = useState("");
  const [qChapters, setQChapters] = useState("");

  const currentBook = useMemo(
    () => books.find((b) => b.id === selectedBookId),
    [books, selectedBookId]
  );

  const effectiveTitle =
    docTitle || currentBook?.title || (selectedBookId ? "Loading…" : "Select a book");
  const effectivePages =
    typeof pagesCount === "number" ? pagesCount : currentBook?.pages;

  // filtr książek
  const filteredBooks = useMemo(() => {
    const s = qBooks.trim().toLowerCase();
    if (!s) return books;
    return books.filter((b) => (b.title || "").toLowerCase().includes(s));
  }, [qBooks, books]);

  // filtr rozdziałów
  const filteredChapters = useMemo(() => {
    const s = qChapters.trim().toLowerCase();
    if (!s) return chapters;
    return chapters.filter((c) => c.title.toLowerCase().includes(s));
  }, [qChapters, chapters]);

  // czy mamy wybraną książkę?
  const hasBook = !!selectedBookId;

  return (
    <aside
      className={[
        "w-full md:w-[380px] rounded-[2rem] border-2 border-white/20",
        "bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10",
        "backdrop-blur-xl shadow-2xl shadow-yellow-400/10",
        "flex flex-col overflow-hidden",
        className,
      ].join(" ")}
      aria-label="Document navigation sidebar"
    >
      {/* Header (sticky) */}
      <div className="p-5 border-b-2 border-white/10 bg-white/5 backdrop-blur-xl sticky top-0 z-10">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-yellow-400 to-yellow-500 flex items-center justify-center shadow-xl shadow-yellow-400/40">
            <BookOpen className="w-6 h-6 text-black" aria-hidden="true" />
          </div>
          <div className="min-w-0">
            <h3 className="text-base font-semibold bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent truncate">
              {effectiveTitle}
            </h3>
            {docSubtitle && (
              <p className="text-xs text-white/70 truncate">{docSubtitle}</p>
            )}
            {typeof effectivePages === "number" && (
              <p className="text-[11px] text-white/50 mt-0.5">{effectivePages} pages</p>
            )}
          </div>
        </div>

        {/* Search – kontekstowo: książki vs rozdziały */}
        <div className="mt-4 relative">
          <Search
            className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-white/50"
            aria-hidden="true"
          />
          {!hasBook ? (
            <input
              value={qBooks}
              onChange={(e) => setQBooks(e.target.value)}
              placeholder="Filter your books…"
              className="w-full pl-9 pr-3 py-2 rounded-xl bg-black/40 border-2 border-white/15 text-sm text-white placeholder:text-white/50 focus:outline-none focus:ring-2 focus:ring-yellow-400/40 focus:border-yellow-400/30 transition-all"
              aria-label="Filter books"
            />
          ) : (
            <input
              value={qChapters}
              onChange={(e) => setQChapters(e.target.value)}
              placeholder="Filter chapters…"
              className="w-full pl-9 pr-3 py-2 rounded-xl bg-black/40 border-2 border-white/15 text-sm text-white placeholder:text-white/50 focus:outline-none focus:ring-2 focus:ring-yellow-400/40 focus:border-yellow-400/30 transition-all"
              aria-label="Filter chapters"
            />
          )}
        </div>

        {/* Error banner */}
        {error && (
          <div
            className="mt-3 flex items-start gap-2 rounded-xl border-2 border-red-500/40 bg-red-500/10 p-3 text-red-200"
            role="alert"
          >
            <AlertTriangle className="w-4 h-4 mt-0.5" aria-hidden="true" />
            <p className="text-xs leading-snug">{error}</p>
          </div>
        )}
      </div>

      {/* Body (scroll) */}
      <div className="flex-1 overflow-auto p-3">
        {/* 1) LISTA KSIĄŻEK, gdy żadna nie wybrana */}
        {!hasBook && (
          <>
            {loadingBooks ? (
              <BooksSkeleton />
            ) : filteredBooks.length === 0 ? (
              <BooksEmpty />
            ) : (
              <ol className="space-y-2" role="list">
                {filteredBooks.map((b) => (
                  <li key={b.id} role="listitem">
                    <button
                      onClick={() => onSelectBook(b.id)}
                      className="group w-full text-left rounded-xl border-2 transition-all px-4 py-3 flex items-start gap-3 border-white/10 hover:border-yellow-300/40 hover:bg-yellow-400/5"
                    >
                      <span className="mt-0.5 inline-flex items-center justify-center w-6 h-6 rounded-lg bg-white/10 border border-white/20 shrink-0">
                        <Hash className="w-3.5 h-3.5 text-white/70" aria-hidden="true" />
                      </span>
                      <span className="flex-1 min-w-0">
                        <p className="text-sm font-semibold text-white/90 truncate">
                          {b.title || "Untitled"}
                        </p>
                        <p className="text-xs text-white/60">
                          {typeof b.pages === "number" ? `${b.pages} pages` : "—"} ·{" "}
                          {b.chunks_count ?? 0} chunks
                        </p>
                      </span>
                    </button>
                  </li>
                ))}
              </ol>
            )}
          </>
        )}

        {/* 2) LISTA ROZDZIAŁÓW, gdy książka wybrana */}
        {hasBook && (
          <>
            {loading ? (
              <SidebarSkeleton />
            ) : filteredChapters.length === 0 ? (
              <EmptyState />
            ) : (
              <ol className="space-y-2" role="list">
                {filteredChapters.map((c, idx) => {
                  const active = c.id === activeChapterId;
                  return (
                    <li key={c.id} role="listitem">
                      <button
                        onClick={() =>
                          onJumpTo({ page: c.page, chapterId: c.id, startTime: c.startTime })
                        }
                        className={[
                          "group w-full text-left rounded-xl border-2 transition-all px-4 py-3 flex items-start gap-3",
                          active
                            ? "border-yellow-300/60 bg-yellow-400/10 shadow-lg shadow-yellow-400/20"
                            : "border-white/10 hover:border-yellow-300/40 hover:bg-yellow-400/5",
                        ].join(" ")}
                        aria-current={active ? "true" : undefined}
                      >
                        <span className="mt-0.5 inline-flex items-center justify-center w-6 h-6 rounded-lg bg-white/10 border border-white/20 shrink-0">
                          <Hash className="w-3.5 h-3.5 text-white/70" aria-hidden="true" />
                        </span>
                        <span className="flex-1 min-w-0">
                          <p className="text-sm font-semibold text-white/90 truncate">
                            {idx + 1}. {c.title}
                          </p>
                          <p className="text-xs text-white/60">
                            {typeof c.page === "number" ? `p.${c.page}` : "—"}
                          </p>
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ol>
            )}

            {/* link do zmiany książki */}
            <div className="mt-3 text-right">
              <button
                onClick={() => onSelectBook("")}
                className="text-xs text-white/60 hover:text-yellow-300 transition"
                title="Change book"
              >
                Change book
              </button>
            </div>
          </>
        )}
      </div>
    </aside>
  );
}

/* SKELETONY I PUSTE STANY */

function BooksSkeleton() {
  return (
    <div className="space-y-2" aria-busy="true" aria-live="polite">
      {Array.from({ length: 6 }).map((_, i) => (
        <div key={i} className="h-12 rounded-xl border-2 border-white/10 bg-white/5 animate-pulse" />
      ))}
    </div>
  );
}

function BooksEmpty() {
  return (
    <div className="p-6 text-center text-white/60">
      <FileText className="w-8 h-8 mx-auto mb-2 text-white/40" aria-hidden="true" />
      <p className="text-sm">No books found.</p>
      <p className="text-xs mt-1 text-white/50">Upload and analyze a book to see it here.</p>
    </div>
  );
}

function SidebarSkeleton() {
  return (
    <div className="space-y-2" aria-busy="true" aria-live="polite">
      {Array.from({ length: 8 }).map((_, i) => (
        <div key={i} className="h-12 rounded-xl border-2 border-white/10 bg-white/5 animate-pulse" />
      ))}
    </div>
  );
}

function EmptyState() {
  return (
    <div className="p-6 text-center text-white/60">
      <FileText className="w-8 h-8 mx-auto mb-2 text-white/40" aria-hidden="true" />
      <p className="text-sm">No chapters detected.</p>
      <p className="text-xs mt-1 text-white/50">Run the analyzer to build a chapter map.</p>
    </div>
  );
}
