"use client";

import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { supabase } from "@/lib/supbase";
type AuthCtx = {
  loading: boolean;
  token: string | null;
  user: { id: string; email?: string | null } | null;
};

const Ctx = createContext<AuthCtx>({ loading: true, token: null, user: null });

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<AuthCtx["user"]>(null);

  useEffect(() => {
    let mounted = true;

    // 1) initial
    (async () => {
      const [{ data: { session } }, { data: { user } }] = await Promise.all([
        supabase.auth.getSession(),
        supabase.auth.getUser(),
      ]);
      if (!mounted) return;
      const t = session?.access_token ?? null;
      setToken(t);
      setUser(user ? { id: user.id, email: user.email } : null);
      // sync do localStorage dla istniejących hooków
      if (typeof window !== "undefined") {
        if (t) localStorage.setItem("AUTH_TOKEN", t);
        else localStorage.removeItem("AUTH_TOKEN");
        if (user?.id) localStorage.setItem("AUTH_USER_ID", user.id);
        else localStorage.removeItem("AUTH_USER_ID");
      }
      setLoading(false);
    })();

    // 2) subskrypcja zmian (login / refresh / logout)
    const { data: sub } = supabase.auth.onAuthStateChange(async (_event, session) => {
      const t = session?.access_token ?? null;
      setToken(t);
      const u = session?.user ? { id: session.user.id, email: session.user.email } : null;
      setUser(u);
      if (typeof window !== "undefined") {
        if (t) localStorage.setItem("AUTH_TOKEN", t);
        else localStorage.removeItem("AUTH_TOKEN");
        if (u?.id) localStorage.setItem("AUTH_USER_ID", u.id);
        else localStorage.removeItem("AUTH_USER_ID");
      }
    });

    return () => {
      mounted = false;
      sub?.subscription?.unsubscribe();
    };
  }, []);

  const value = useMemo(() => ({ loading, token, user }), [loading, token, user]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth() {
  return useContext(Ctx);
}
