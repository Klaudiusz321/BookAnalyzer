"use client";
import { useEffect } from "react";
import { supabase } from "@/lib/supbase";
import { useRouter } from "next/navigation";

export default function AuthCallback() {
  const router = useRouter();

  useEffect(() => {
    (async () => {
      const { data: { session } } = await supabase.auth.getSession();
      router.replace(session ? "/app" : "/");
    })();
  }, [router]);

  return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="text-center">
        <div className="bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 rounded-3xl border-2 border-white/20 backdrop-blur-xl p-12 shadow-2xl shadow-yellow-400/10">
          <h1 className="text-2xl font-bold text-white mb-4">Signing you in…</h1>
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-yellow-400 mx-auto"></div>
        </div>
      </div>
    </div>
  );
}
