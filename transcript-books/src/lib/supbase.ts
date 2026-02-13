/**
 * Local auth & database helpers — drop-in replacement for the Supabase
 * client that was previously exported from this file.
 *
 * For local development:
 *  - A hard-coded "local-dev-user" is always logged in.
 *  - signInWithGoogle / signOut simply toggle a flag in localStorage.
 *  - Database operations are forwarded to /api/db route which uses SQLite.
 */
"use client";

// ── Fake local user ────────────────────────────────────────────────
const LOCAL_USER = { id: "local-dev-user", email: "dev@localhost" };
const LOCAL_TOKEN = "local-dev-token";

// ── Auth state listeners ───────────────────────────────────────────
type AuthChangeCallback = (
  event: string,
  session: { access_token: string; user: typeof LOCAL_USER } | null
) => void;

const listeners = new Set<AuthChangeCallback>();

function notifyListeners(loggedIn: boolean) {
  const session = loggedIn
    ? { access_token: LOCAL_TOKEN, user: LOCAL_USER }
    : null;
  listeners.forEach((cb) => cb(loggedIn ? "SIGNED_IN" : "SIGNED_OUT", session));
}

function isLoggedIn(): boolean {
  if (typeof window === "undefined") return false;
  return localStorage.getItem("AUTH_TOKEN") !== null;
}

// ── Supabase-compatible "auth" shim ────────────────────────────────
const auth = {
  async getSession() {
    if (!isLoggedIn()) return { data: { session: null }, error: null };
    return {
      data: {
        session: { access_token: LOCAL_TOKEN, user: LOCAL_USER },
      },
      error: null,
    };
  },

  async getUser() {
    if (!isLoggedIn()) return { data: { user: null }, error: null };
    return { data: { user: LOCAL_USER }, error: null };
  },

  async signInWithOAuth(_opts?: unknown) {
    if (typeof window !== "undefined") {
      localStorage.setItem("AUTH_TOKEN", LOCAL_TOKEN);
      localStorage.setItem("AUTH_USER_ID", LOCAL_USER.id);
    }
    notifyListeners(true);
    if (typeof window !== "undefined") {
      window.location.href = "/app";
    }
  },

  async signOut() {
    if (typeof window !== "undefined") {
      localStorage.removeItem("AUTH_TOKEN");
      localStorage.removeItem("AUTH_USER_ID");
    }
    notifyListeners(false);
  },

  onAuthStateChange(callback: AuthChangeCallback) {
    listeners.add(callback);
    return {
      data: {
        subscription: {
          unsubscribe() {
            listeners.delete(callback);
          },
        },
      },
    };
  },
};

// ── "supabase" shim — keeps the import interface identical ─────────
export const supabase = { auth } as any;

// ── Named helper exports (used by some files) ─────────────────────

export async function signInWithGoogle(redirectTo?: string) {
  await auth.signInWithOAuth({ provider: "google", options: { redirectTo } });
}

export async function signOut() {
  await auth.signOut();
}

export async function getAccessToekn(): Promise<string | null> {
  const {
    data: { session },
  } = await auth.getSession();
  return session?.access_token ?? null;
}

export async function uploadViaBackendWithUser(file: File) {
  const [
    { data: { session } },
    { data: { user } },
  ] = await Promise.all([auth.getSession(), auth.getUser()]);

  if (!session?.access_token || !user?.id) throw new Error("Not authenticated");

  const fd = new FormData();
  fd.append("file", file);
  fd.append("title", file.name);
  fd.append("user_id", user.id);

  const res = await fetch(`${process.env.NEXT_PUBLIC_BACKEND}/ingest`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${session.access_token}`,
      "X-User-Id": user.id,
    },
    body: fd,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
