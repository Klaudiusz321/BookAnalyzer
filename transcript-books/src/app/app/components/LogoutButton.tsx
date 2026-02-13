// app/app/components/LogoutButton.tsx
"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { LogOut } from "lucide-react";
import { supabase } from "@/lib/supbase";

export default function LogoutButton() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const handle = async () => {
    try {
      setLoading(true);
      await supabase.auth.signOut();
      router.replace("/");
      router.refresh();
    } finally {
      setLoading(false);
    }
  };

  return (
    <button
      onClick={handle}
      disabled={loading}
      aria-busy={loading ? "true" : "false"}
      className={[
        "group relative inline-flex w-full items-center justify-center gap-2",
        "rounded-xl px-4 py-2 text-sm font-semibold",
        "border border-yellow-400/40 bg-yellow-500/10 text-yellow-200",
        "shadow-[0_0_12px_rgba(239,68,68,.25)]",
        "hover:bg-yellow-500/20 hover:border-yellow-300/60 hover:shadow-[0_0_24px_rgba(239,68,68,.35)]",
        "active:scale-[0.98] transition focus:outline-none focus:ring-2 focus:ring-yellow-400/40",
        "disabled:opacity-60 disabled:cursor-not-allowed",
      ].join(" ")}
    >
      <LogOut className="h-4 w-4 transition-transform group-hover:-translate-x-0.5" />
      {loading ? "Signing out…" : "Sign Out"}
      <span className="pointer-events-none absolute inset-0 rounded-xl bg-gradient-to-r from-red-400/0 via-red-400/5 to-red-400/0 blur-lg opacity-0 group-hover:opacity-100 transition" />
    </button>
  );
}
