"use client";
import { useEffect, useState } from "react";
import { supabase } from "@/lib/supbase";

function apiBase() {
  return process.env.NEXT_PUBLIC_BACKEND ?? process.env.NEXT_PUBLIC_BACKEND ?? "";
}

function withBearer(t?: string | null) {
  if (!t) return undefined;
  return t.startsWith("Bearer ") ? t : `Bearer ${t}`;
}

export function useAccountPlan() {
  const [plan, setPlan] = useState<"free" | "premium" | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const base = apiBase();
        if (!base) throw new Error("API base not configured");

        const { data: { session } } = await supabase.auth.getSession();
        const token = withBearer(session?.access_token);
        if (!token) throw new Error("Not authenticated");

        // ZMIEŃ na `${base}/my/account/plan` jeśli podpiąłeś router z prefixem /my
        const res = await fetch(`${base}/plan`, {
          headers: { Accept: "application/json", Authorization: token },
          cache: "no-store",
        });
        const json = await res.json().catch(() => ({}));
        if (!active) return;
        if (!res.ok || !json?.plan) {
          setPlan("free"); // fallback, nie blokuj UI
        } else {
          setPlan(json.plan);
        }
      } catch {
        if (!active) return;
        setPlan("free");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => { active = false; };
  }, []);

  return { plan, loading };
}
