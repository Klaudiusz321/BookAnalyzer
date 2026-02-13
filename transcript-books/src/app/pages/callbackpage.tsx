"use client";

import { useEffect } from "react";
import { supabase } from "@/lib/supbase"; // zostaw jak u Ciebie
import { useRouter } from "next/navigation";
import { BookOpen, Sparkles } from "lucide-react";

export default function AuthCallback() {
  const router = useRouter();

  useEffect(() => {
    // 1) natychmiast sprawdź istniejącą sesję
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (session) router.replace("/app");
    });

    // 2) nasłuchuj zdarzenia zalogowania w tym oknie
    const { data: sub } = supabase.auth.onAuthStateChange((_event, session) => {
      router.replace(session ? "/app" : "/");
    });

    return () => {
      sub?.subscription?.unsubscribe?.();
    };
  }, [router]);

  return (
    <div className="min-h-screen flex items-center justify-center relative overflow-hidden">
      <BackgroundGlow />

      <div className="relative z-10 w-[420px] max-w-full mx-auto">
        <div className="bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 rounded-3xl border-2 border-white/20 backdrop-blur-xl p-10 shadow-2xl shadow-yellow-400/10 text-center">
          <div className="mx-auto mb-6">
            <BookLoader />
          </div>

          <h1
            className="text-2xl font-black bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent"
            aria-live="polite"
          >
            Signing you in…
          </h1>
          <p className="mt-2 text-white/70">Preparing your library & bookmarks</p>
        </div>
      </div>
    </div>
  );
}

/* --- tiny animated "book" --- */
function BookLoader() {
  return (
    <div className="relative mx-auto w-24 h-24">
      <div className="absolute inset-0 rounded-2xl bg-gradient-to-br from-yellow-400 to-yellow-500 blur-xl opacity-30 animate-pulse" />
      <div className="relative w-full h-full flex items-center justify-center">
        <div className="relative w-16 h-12">
          {/* grzbiet */}
          <span className="absolute inset-y-0 left-0 w-1.5 bg-yellow-400/80 rounded-full animate-pulse" aria-hidden />

          {/* okładka (animowany flip) */}
          <div className="absolute inset-y-0 left-1 w-6 bg-gradient-to-b from-yellow-400 to-yellow-500 rounded-l-lg shadow-lg shadow-yellow-400/40 origin-left animate-[coverFlip_1.4s_ease-in-out_infinite]" />

          {/* strony */}
          <div className="absolute inset-y-1 left-6 right-1 rounded-r-lg bg-white/90 backdrop-blur-sm shadow-md overflow-hidden">
            <div className="absolute top-1 left-1 right-1 h-0.5 bg-yellow-300/70" />
            <div className="absolute top-3 left-1 right-1 h-0.5 bg-yellow-300/40" />
            <div className="absolute top-5 left-1 right-1 h-0.5 bg-yellow-300/40" />
          </div>

          {/* iskierki */}
          <Sparkles className="absolute -top-2 -right-2 w-5 h-5 text-yellow-400 animate-pulse" />
        </div>
      </div>

      <style jsx>{`
        @keyframes coverFlip {
          0%, 100% { transform: rotateY(0deg); }
          50% { transform: rotateY(-160deg); }
        }
      `}</style>
    </div>
  );
}

/* — subtelne tło jak u Ciebie — */
function BackgroundGlow() {
  return (
    <>
      <div className="absolute -top-32 -right-32 w-96 h-96 rounded-full bg-yellow-500/10 blur-3xl" />
      <div className="absolute -bottom-24 -left-24 w-80 h-80 rounded-full bg-yellow-400/10 blur-3xl" />
    </>
  );
}
