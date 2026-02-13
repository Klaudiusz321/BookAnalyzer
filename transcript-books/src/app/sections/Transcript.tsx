"use client";

import React, { useRef, useState } from "react";
import { Upload, Link2, FileText, ShieldCheck, Zap } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { LIMITS } from "@/lib/limits";
import {
  fetchBookSummaryFreeUpload,
  fetchPreviewFromUrl,
  fetchPreviewFromPaste,
} from "@/lib/api";
import Display from "../app/transcript/components/display"; // upewnij się, że ścieżka jest poprawna

type Mode = "upload" | "isbn" | "paste";
const CLIENT_LIMITS = LIMITS.free;

export default function AnalyzeSection() {
  const [mode, setMode] = useState<Mode>("upload");
  const fileRef = useRef<HTMLInputElement | null>(null);
  const [fileName, setFileName] = useState<string | null>(null);
  const [fileObj, setFileObj] = useState<File | null>(null);
  const [isbnOrUrl, setIsbnOrUrl] = useState("");
  const [raw, setRaw] = useState("");
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [showPreview, setShowPreview] = useState(false);



  function isUrl(s: string) {
    return /^https?:\/\//i.test(s.trim());
  }
  function isIsbn(s: string) {
    const t = s.replace(/[-\s]/g, "");
    return /^[0-9Xx]{10}$/.test(t) || /^[0-9]{13}$/.test(t);
  }

  async function handlePreview() {
    setErr(null);
    setLoading(true);
    try {
      if (mode === "upload") {
        if (!fileObj) throw new Error("Choose a PDF/EPUB file first.");
        // NIE fetchujemy tutaj — Display zrobi call do /preview
        setShowPreview(true);
        return;
      }

      if (mode === "isbn") {
        setErr("URL/ISBN preview is not available yet. Please upload a file.");
        setShowPreview(false);
        return;
      }


      if (mode === "paste") {
        setErr("Paste preview is not available yet. Please upload a file.");
        setShowPreview(false);
        return;
      }

      // paste
      const text = raw.slice(0, CLIENT_LIMITS.maxPasteChars).trim();
      if (!text) throw new Error("Paste a chapter or excerpt first.");
      if (text.length < 500) throw new Error("Please paste at least 500 characters.");
      await fetchPreviewFromPaste(text, { title: text.slice(0, 80) });
      setShowPreview(false);
    } catch (e: any) {
      setErr(e?.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  // resetuj preview przy przełączaniu zakładek
  function switchMode(m: Mode) {
    setMode(m);
    setErr(null);
    setShowPreview(false);
  }

  return (
    <section id="analyze" className="min-h-[70vh] w-full flex items-center justify-center px-6">
      <div className="w-full max-w-5xl">
        {/* heading */}
        <div className="text-center">
          <h1 className="text-4xl md:text-5xl font-extrabold tracking-tight bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
            Analyze a book in one click
          </h1>
          <p className="mt-3 text-white/70">
            Upload a book or paste an ISBN/URL. Get a <span className="text-yellow-200/90">free preview</span>.
          </p>
        </div>

        {/* card */}
        <div className="mt-10 rounded-[3rem] border-2 border-white/20 bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 backdrop-blur-xl shadow-2xl shadow-yellow-400/10 p-6">
          <div className="mx-auto max-w-3xl">
            {/* tabs */}
            <div className="flex items-center justify-center gap-2">
              <Tab active={mode === "upload"} onClick={() => switchMode("upload")} icon={<Upload className="w-4 h-4" />}>
                Upload PDF/EPUB
              </Tab>
              {/* <Tab active={mode === "isbn"} onClick={() => switchMode("isbn")} icon={<Link2 className="w-4 h-4" />}>
                ISBN / URL
              </Tab>
              <Tab active={mode === "paste"} onClick={() => switchMode("paste")} icon={<FileText className="w-4 h-4" />}>
                Paste text
              </Tab> */}
            </div>

            {/* body */}
            <div className="mt-6">
              {mode === "upload" && (
                <div
                  className="group relative flex flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed border-white/20 bg-black/30 p-8 text-center hover:border-yellow-300/40 transition-all"
                  onClick={() => fileRef.current?.click()}
                >
                  <input
                    ref={fileRef}
                    type="file"
                    accept=".pdf,.epub"
                    className="hidden"
                    onChange={(e) => {
                      const f = e.target.files?.[0] || null;
                      setFileObj(f);
                      setFileName(f ? f.name : null);
                      setShowPreview(false);
                      setErr(null);
                    }}
                  />
                  <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-yellow-400 to-yellow-500 flex items-center justify-center shadow-lg shadow-yellow-400/40">
                    <Upload className="w-6 h-6 text-black" />
                  </div>
                  <p className="text-white/90">
                    {fileName ? <span className="font-medium">{fileName}</span> : "Drag & drop your book here"}
                  </p>
                  <p className="text-xs text-white/60">PDF or EPUB</p>
                  <Button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      fileRef.current?.click();
                    }}
                    className="mt-2 px-6 rounded-xl bg-yellow-400 border border-white/10 hover:bg-yellow-500"
                  >
                    Choose file
                  </Button>
                </div>
              )}

              {mode === "isbn" && (
                <div className="rounded-2xl border-2 border-white/20 bg-black/30 p-6">
                  <label className="block text-sm text-white/70 mb-2">Paste ISBN or public URL</label>
                  <input
                    value={isbnOrUrl}
                    onChange={(e) => setIsbnOrUrl(e.target.value)}
                    placeholder="e.g. 9780141439518 or https://example.com/book"
                    className="w-full rounded-xl bg-black/50 border-2 border-white/20 px-4 py-3 text-white placeholder:text-white/50 focus:outline-none focus:ring-2 focus:ring-yellow-400/40 focus:border-yellow-400/30"
                  />
                </div>
              )}

              {mode === "paste" && (
                <div className="rounded-2xl border-2 border-white/20 bg-black/30 p-6">
                  <label className="block text-sm text-white/70 mb-2">Paste a chapter or excerpt</label>
                  <textarea
                    rows={8}
                    value={raw}
                    onChange={(e) => setRaw(e.target.value.slice(0, CLIENT_LIMITS.maxPasteChars))}
                    placeholder="Paste text here…"
                    className="w-full rounded-xl bg-black/50 border-2 border-white/20 px-4 py-3 text-white placeholder:text-white/50 focus:outline-none focus:ring-2 focus:ring-yellow-400/40 focus:border-yellow-400/30"
                  />
                  <div className="mt-1 text-right text-xs text-white/60"> characters left</div>
                </div>
              )}
            </div>

            {/* actions */}
            <div className="mt-6 flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
              <Button
                onClick={handlePreview}
                disabled={
                  loading ||
                  (mode === "upload" && !fileObj) ||
                  (mode === "isbn" && !isbnOrUrl.trim()) ||
                  (mode === "paste" && !raw.trim())
                }
                className="flex-1 inline-flex items-center justify-center gap-2 px-6 py-4 rounded-2xl bg-gradient-to-br from-yellow-400 to-yellow-500 text-black text-base font-semibold shadow-xl shadow-yellow-400/40 transform hover:scale-[1.03] active:scale-[0.99] transition-all disabled:opacity-60"
              >
                <Zap className="w-5 h-5" />
                {loading ? "Starting…" : "Get free preview"}
              </Button>
            </div>

            {/* PREVIEW — tylko po wgraniu pliku */}
            {mode === "upload" && showPreview && fileObj && (
            <div className="mt-8">
              <Display
                runKey={`${fileObj.name}:${fileObj.size}:${fileObj.lastModified}`}
                loader={async () => {
                  // bezpieczeństwo:
                  if (!fileObj) throw new Error("No file selected.");
                  const title = fileName?.replace(/\.[^.]+$/, "") || undefined;
                  const res = await fetchBookSummaryFreeUpload(fileObj, { title });
                  return {
                    summary_text: res.summary_text,
                    section_summaries: res.section_summaries,
                  };
                }}
              />
            </div>
          )}

            {err && <div className="mt-3 text-sm text-red-300">{err}</div>}

            {/* footnotes */}
            <div className="mt-5 flex flex-col md:flex-row items-center justify-between gap-3 text-xs text-white/60">
              <div className="inline-flex items-center gap-2">
                <ShieldCheck className="w-4 h-4" />
                We only store your files for processing; you can delete them anytime.
              </div>
              <div>Preview includes selected chapters & key insights; full export after sign-in.</div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

/* small tab btn */
function Tab({
  active,
  onClick,
  children,
  icon,
}: {
  active: boolean;
  onClick: () => void;
  children: React.ReactNode;
  icon?: React.ReactNode;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "inline-flex items-center gap-2 rounded-xl px-4 py-2 border text-sm transition-all",
        active
          ? "bg-gradient-to-br from-yellow-400 to-yellow-500 text-black border-yellow-300/60 shadow-md shadow-yellow-400/30"
          : "bg-white/5 text-white/80 border-white/15 hover:bg-white/10"
      )}
    >
      {icon}
      {children}
    </button>
  );
}
