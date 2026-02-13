"use client";

import { useEffect, useState } from "react";
import { supabase } from "@/lib/supbase";
import { useRouter } from "next/navigation";

export default function RequireAuth({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    let mounted = true;
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (!mounted) return;
      if (!session) router.replace("/"); 
      setChecking(false);
    });
  }, [router]);

  if (checking) {
    return <div className="p-6 text-white/70">Checking session…</div>;
  }
  return <>{children}</>;
}
