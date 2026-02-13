"use client";

import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Upload, Wand2, ArrowRight, ShieldCheck, BookOpen } from "lucide-react";

export default function Hero() {
  const router = useRouter();

  return (
    <section id="hero" className="relative min-h-screen flex items-center justify-center overflow-hidden">
      {/* Dekory tła */}
      <div className="pointer-events-none absolute inset-0 -z-10">
        <div className="absolute -top-32 left-1/2 -translate-x-1/2 w-[60rem] h-[60rem] rounded-full  to-transparent blur-3xl" />
        <div className="absolute bottom-0 right-0 w-[28rem] h-[28rem] rounded-full bg-gradient-to-tr from-white/10 to-transparent blur-2xl" />
      </div>

      <div className="w-full max-w-7xl px-6">
        {/* Nagłówek */}
        <div className="text-center">
          

          <h1 className="mt-4 text-4xl md:text-6xl lg:text-7xl font-extrabold leading-tight bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
            Your personal book analyzer
          </h1>

          <p className="mt-4 max-w-2xl mx-auto text-base md:text-lg text-white/80">
            Upload any PDF or research paper and get summaries, highlights, flashcards —
            all with exact page citations.
          </p>
        </div>

        {/* Karta hero z podglądem */}
        <div className="mt-10">
          <div className="rounded-[3rem] border-2 border-white/20 bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 backdrop-blur-xl shadow-2xl shadow-yellow-400/10 p-6">
            {/* podgląd produktu – desktop */}
            <div className="hidden md:grid grid-cols-[1.4fr_1fr] gap-6">
              {/* Chat preview */}
              <div className="rounded-2xl border-2 border-white/15 bg-black/30 p-5">
                <div className="space-y-3">
                  <Bubble who="user">Give me a chapter-by-chapter summary.</Bubble>
                  <Bubble who="ai">
                    Sure! Here’s a concise map of the book — tap any chapter to see key ideas and quotes with page refs.
                  </Bubble>
                  <Bubble who="user">What pages mention “Bayesian inference”?</Bubble>
                  <Bubble who="ai">Ch. 3 (p. 41–55) and Ch. 6 (p. 122–137). I can extract the core formulas and examples.</Bubble>
                </div>
              </div>

              {/* Document preview */}
              <div className="rounded-2xl border-2 border-white/15 bg-black/30 p-4">
                <div className="h-[220px] rounded-xl bg-white/8 border border-white/10 animate-pulse" />
                <div className="mt-4 space-y-2">
                  <Line />
                  <Line w="80%" />
                  <Line w="65%" />
                  <Line w="90%" />
                </div>
              </div>
            </div>

            {/* CTA */}
            <div className="mt-6 flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
              <Button
                onClick={() => router.push("/app/books")}
                className="flex-1 inline-flex items-center justify-center gap-2 px-8 py-6 rounded-2xl bg-gradient-to-br from-yellow-400 to-yellow-500 text-black text-base font-semibold shadow-xl shadow-yellow-400/40 transform hover:scale-[1.03] active:scale-[0.99] transition-all"
              >
                <Upload className="w-5 h-5" />
                Analyze a book
              </Button>

              <Button
                onClick={() => router.push("/app/books?demo=1")}
                variant="outline"
                className="flex-1 inline-flex items-center justify-center gap-2 px-8 py-6 rounded-2xl border-2 border-white/20 bg-white/5 text-white hover:bg-white/10"
              >
                Try sample
                <ArrowRight className="w-5 h-5" />
              </Button>
            </div>

            {/* Punkty zaufania */}
            <div className="mt-4 grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs text-white/70">
              <BadgeLine icon={<BookOpen className="w-4 h-4" />} text="Chapter-aware answers & citations" />
              <BadgeLine icon={<ShieldCheck className="w-4 h-4" />} text="Your files stay private — delete anytime" />
              <BadgeLine icon={<Wand2 className="w-4 h-4" />} text="Export notes & flashcards in one click" />
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

/* — helpers — */

function Bubble({ who, children }: { who: "user" | "ai"; children: React.ReactNode }) {
  const isUser = who === "user";
  return (
    <div
      className={[
        "max-w-[90%] rounded-2xl px-4 py-3 text-sm",
        isUser
          ? "ml-auto bg-white/10 border border-white/20"
          : "mr-auto bg-gradient-to-br from-yellow-400/20 to-yellow-500/10 border border-yellow-300/30",
      ].join(" ")}
    >
      {children}
    </div>
  );
}

function Line({ w = "100%" }: { w?: string }) {
  return <div className="h-3 rounded bg-white/10" style={{ width: w }} />;
}

function BadgeLine({ icon, text }: { icon: React.ReactNode; text: string }) {
  return (
    <div className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-3 py-2">
      {icon}
      <span>{text}</span>
    </div>
  );
}
