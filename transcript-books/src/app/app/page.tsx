"use client";

import { Upload, BookOpen, Sparkles, Zap, TrendingUp } from "lucide-react";
import { useRouter } from "next/navigation";
import RecentActivitiesTable from "./transcript/components/ActivitiesTable";
import YourBooks from "./components/YourBooks";




export default function AppPage() {
  const router = useRouter();


  return (
    <section className="relative min-h-screen overflow-hidden">
      {/* Animated Background */}
      <div className="fixed inset-0 -z-10">
        <div className="absolute inset-0 bg-gradient-to-br from-black via-zinc-900 to-black" />
        <div className="absolute top-0 left-1/4 w-96 h-96 bg-yellow-400/20 rounded-full blur-3xl animate-pulse" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-yellow-500/10 rounded-full blur-3xl animate-pulse delay-1000" />
      </div>

      {/* Hero Section */}
      <div className="container mx-auto px-6 pt-12 pb-8">
        <div className="text-center mb-12 space-y-4">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-yellow-400/10 border border-yellow-400/20 backdrop-blur-sm">
            <Sparkles className="w-4 h-4 text-yellow-400" />
            <span className="text-sm font-semibold text-yellow-300">AI-Powered Analysis</span>
          </div>
          <h1 className="text-5xl md:text-6xl font-black tracking-tight">
            <span className="bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
              Transform Books Into
            </span>
            <br />
            <span className="bg-gradient-to-r from-yellow-400 via-yellow-300 to-white bg-clip-text text-transparent">
              Actionable Insights
            </span>
          </h1>
          <p className="text-xl text-zinc-400 max-w-2xl mx-auto">
            Analyze documents in seconds with AI. Get summaries, citations, and deep insights.
          </p>
        </div>

        {/* Feature Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 max-w-5xl mx-auto mb-16">
          {/* Card 1: Quick Summary */}
          <div onClick={() => router.push("/app/transcript")} className="group relative cursor-pointer">
            <div className="absolute inset-0 bg-gradient-to-br from-yellow-400/20 to-yellow-600/20 rounded-[2.5rem] blur-xl group-hover:blur-2xl transition-all duration-500" />
            <div className="relative bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 rounded-[2.5rem] backdrop-blur-xl border-2 border-white/20 p-8 hover:border-yellow-400/40 transition-all duration-500 group-hover:scale-[1.02]">
              <div className="flex items-start gap-4 mb-6">
                <div className="p-4 bg-gradient-to-br from-yellow-400 to-yellow-500 rounded-2xl shadow-xl shadow-yellow-400/40 group-hover:shadow-yellow-400/60 transition-all duration-300 group-hover:scale-110">
                  <Zap className="w-8 h-8 text-black" />
                </div>
                <div className="flex-1">
                  <h3 className="text-2xl font-bold bg-gradient-to-r from-white to-yellow-200 bg-clip-text text-transparent mb-2">
                    Quick Summary
                  </h3>
                  <div className="inline-flex items-center gap-1 px-2 py-1 rounded-full bg-yellow-400/20 border border-yellow-400/30">
                    <span className="text-xs font-semibold text-yellow-300">Fast</span>
                  </div>
                </div>
              </div>
              <p className="text-white/70 text-base leading-relaxed mb-4">
                Upload PDFs, EPUBs, or paste text. Get AI-generated summaries with key insights and citations in seconds.
              </p>
              <div className="flex items-center gap-2 text-yellow-400 font-semibold group-hover:gap-3 transition-all">
                <span>Start analyzing</span>
                <Upload className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
              </div>
            </div>
          </div>

          {/* Card 2: Deep Analysis */}
          <div onClick={() => router.push("/app/transcript")} className="group relative cursor-pointer">
            <div className="absolute inset-0 bg-gradient-to-br from-yellow-500/20 to-yellow-700/20 rounded-[2.5rem] blur-xl group-hover:blur-2xl transition-all duration-500" />
            <div className="relative bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 rounded-[2.5rem] backdrop-blur-xl border-2 border-white/20 p-8 hover:border-yellow-400/40 transition-all duration-500 group-hover:scale-[1.02]">
              <div className="flex items-start gap-4 mb-6">
                <div className="p-4 bg-gradient-to-br from-yellow-400 to-yellow-600 rounded-2xl shadow-xl shadow-yellow-500/40 group-hover:shadow-yellow-500/60 transition-all duration-300 group-hover:scale-110">
                  <BookOpen className="w-8 h-8 text-black" />
                </div>
                <div className="flex-1">
                  <h3 className="text-2xl font-bold bg-gradient-to-r from-white to-yellow-200 bg-clip-text text-transparent mb-2">
                    Deep Analysis
                  </h3>
                  <div className="inline-flex items-center gap-1 px-2 py-1 rounded-full bg-purple-400/20 border border-purple-400/30">
                    <span className="text-xs font-semibold text-purple-300">Pro</span>
                  </div>
                </div>
              </div>
              <p className="text-white/70 text-base leading-relaxed mb-4">
                Chapter-wise summaries, concept graphs, character analysis, and source-linked citations for research.
              </p>
              <div className="flex items-center gap-2 text-yellow-400 font-semibold group-hover:gap-3 transition-all">
                <span>Explore features</span>
                <TrendingUp className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
              </div>
            </div>
          </div>
        </div>

        {/* CTA Button */}
        <div className="flex justify-center mb-16">
          <button
            onClick={() => router.push("/app/transcript")}
            className="group relative px-10 py-5 rounded-2xl bg-gradient-to-r from-yellow-400 via-yellow-500 to-yellow-600 text-black text-lg font-bold shadow-2xl shadow-yellow-400/50 hover:shadow-yellow-400/70 transform hover:scale-105 active:scale-95 transition-all duration-300"
          >
            <span className="relative z-10 flex items-center gap-3">
              <Sparkles className="w-5 h-5" />
              Start Analyzing Now
              <Sparkles className="w-5 h-5" />
            </span>
            <div className="absolute inset-0 rounded-2xl bg-gradient-to-r from-yellow-300 to-yellow-500 opacity-0 group-hover:opacity-100 blur-xl transition-opacity duration-300" />
          </button>
        </div>
           <YourBooks />
      

        {/* Recent Activities */}
        <div className="relative">
          <div className="absolute inset-0 bg-gradient-to-b from-transparent via-yellow-400/5 to-transparent rounded-3xl blur-2xl" />
          <RecentActivitiesTable className="relative max-w-6xl mx-auto min-h-[50vh]" />
        </div>
      </div>
    </section>
  );
}
