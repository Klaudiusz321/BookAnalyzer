"use client";

import Upload from "./components/Upload";
import Display from "./components/display";
import { useState } from "react";
import { fetchBookSummary } from "@/lib/api";
import { FileText, Sparkles } from "lucide-react";

export default function TranscriptPage() {
  const [file, setFile] = useState<File | null>(null);
  const [token, setToken] = useState<string | null>(null);

  return (
    <section className="min-h-screen relative overflow-hidden">
      {/* Animated Background */}
      <div className="fixed inset-0 -z-10">
        <div className="absolute inset-0 bg-gradient-to-br from-black via-zinc-900 to-black" />
        <div className="absolute top-1/4 left-1/3 w-96 h-96 bg-yellow-400/10 rounded-full blur-3xl animate-pulse" />
        <div className="absolute bottom-1/3 right-1/4 w-96 h-96 bg-yellow-500/5 rounded-full blur-3xl animate-pulse delay-1000" />
      </div>

      <div className="container mx-auto px-6 py-12">
        {/* Header */}
        <div className="text-center mb-12 space-y-4">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-yellow-400/10 border border-yellow-400/20 backdrop-blur-sm">
            <FileText className="w-4 h-4 text-yellow-400" />
            <span className="text-sm font-semibold text-yellow-300">Document Analysis</span>
          </div>
          <h1 className="text-4xl md:text-5xl font-black tracking-tight">
            <span className="bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
              Upload & Analyze
            </span>
          </h1>
          <p className="text-lg text-zinc-400 max-w-2xl mx-auto">
            Upload your PDF and get AI-powered summaries with key insights instantly
          </p>
        </div>

        {/* Main Content */}
        <div className="max-w-5xl mx-auto">
          <div className="grid grid-cols-1 gap-8">
            {/* Upload Section */}
            <div className="relative">
              <div className="absolute inset-0 bg-gradient-to-r from-yellow-400/20 to-yellow-500/20 rounded-3xl blur-2xl" />
              <div className="relative">
                <Upload onUpload={(f, t) => { setFile(f); setToken(t); }} />
              </div>
            </div>

            {/* Results Section */}
            {file && token && (
              <div className="relative animate-fadeIn">
                <div className="absolute inset-0 bg-gradient-to-r from-yellow-400/10 to-yellow-500/10 rounded-3xl blur-xl" />
                <div className="relative">
                  <div className="mb-6 flex items-center gap-3">
                    <div className="p-2 bg-gradient-to-br from-yellow-400 to-yellow-500 rounded-xl shadow-lg shadow-yellow-400/30">
                      <Sparkles className="w-5 h-5 text-black" />
                    </div>
                    <div>
                      <h2 className="text-xl font-bold bg-gradient-to-r from-white to-yellow-200 bg-clip-text text-transparent">
                        Analysis Results
                      </h2>
                      <p className="text-sm text-zinc-400">{file.name}</p>
                    </div>
                  </div>
                  <Display
                    runKey={`${file.name}:${file.size}:${file.lastModified}`}
                    loader={async () => {
                      const res = await fetchBookSummary(file, token);
                      return { summary_text: res.summary_text, section_summaries: res.section_summaries };
                    }}
                  />
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
