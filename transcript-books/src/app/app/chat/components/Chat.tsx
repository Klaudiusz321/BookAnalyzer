"use client";

import { useState, KeyboardEvent } from "react";
import { supabase } from "@/lib/supbase"; // <-- poprawiony import

type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  text: string;
  ts?: string;
  ref?: { page?: number };
};

interface ChatProps {
  className?: string;
  height?: number | string;
}

export default function Chat({ className = "", height = "78vh" }: ChatProps) {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    const text = input.trim();
    if (!text || loading) return;

    setMessages((prev) => [
      ...prev,
      { id: crypto.randomUUID(), role: "user", text, ts: new Date().toISOString() },
    ]);
    setInput("");
    setLoading(true);

    try {
      // opcjonalnie pobierz token i dołącz w nagłówku
      const { data: { session } } = await supabase.auth.getSession();

      const res = await fetch("/api/chat", {
        method: "POST",
        headers: {
          "content-type": "application/json",
          // jeśli cookies z auth-helpers już działają, ten nagłówek nie jest konieczny,
          // ale nie zaszkodzi (backend może go też użyć):
          Authorization: session?.access_token ? `Bearer ${session.access_token}` : "",
        },
        body: JSON.stringify({ message: text }),
      });

      if (res.status === 401) {
        setMessages((p) => [...p, { id: crypto.randomUUID(), role: "assistant", text: "⚠️ Please sign in to use the chat." }]);
        return;
      }
      if (res.status === 402) {
        const data = await res.json().catch(() => ({}));
        setMessages((p) => [
          ...p,
          {
            id: crypto.randomUUID(),
            role: "assistant",
            text: data.message ?? "💎 This feature is for premium users only. Upgrade to Premium to unlock chat.",
          },
        ]);
        return;
      }

      const data = await res.json();
      const reply = data.reply ?? data.message ?? "No response.";
      setMessages((p) => [
        ...p,
        { id: crypto.randomUUID(), role: "assistant", text: reply, ts: new Date().toISOString() },
      ]);
    } catch (e) {
      console.error("Chat error:", e);
      setMessages((p) => [
        ...p,
        { id: crypto.randomUUID(), role: "assistant", text: "⚠️ Something went wrong. Please try again." },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") handleSend();
  };

  return (
    <div className={`rounded-3xl border-2 border-white/20 bg-gradient-to-br p-6 flex flex-col shadow-2xl shadow-yellow-400/10 ${className}`} style={{ height }}>
      <div className="flex-1 flex flex-col overflow-y-auto space-y-3 pr-2">
        {messages.map((m) => (
          <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[70%] px-4 py-3 rounded-xl ${m.role === "user" ? "bg-yellow-500 text-black" : "bg-white/10 text-white"}`}>
              {m.text}
            </div>
          </div>
        ))}
        {messages.length === 0 && <p className="text-white/50 text-center mt-6">Ask something about your uploaded books…</p>}
      </div>

      <div className="mt-6 rounded-2xl sticky bottom-0 -mx-6 -mb-6 px-6 pt-4 pb-3 backdrop-blur-xl border-t-2 border-white/20">
        <div className="flex items-center gap-3">
          <input
            type="text"
            placeholder="Ask anything..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={loading}
            className="flex-1 rounded-xl bg-black/50 border-2 border-white/20 px-6 py-3 text-white placeholder:text-white/60 focus:outline-none focus:ring-2 focus:ring-yellow-400/50 focus:border-yellow-400/40 transition-all duration-300 disabled:opacity-60"
          />
          <button
            onClick={handleSend}
            disabled={loading || !input.trim()}
            className="rounded-xl px-4 py-3 bg-gradient-to-r from-yellow-400 to-yellow-500 text-black hover:from-yellow-500 hover:to-yellow-600 disabled:opacity-50 transition-all duration-300 transform hover:scale-105 shadow-lg shadow-yellow-400/30"
            aria-label="Send message"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
            </svg>
          </button>
        </div>
      </div>
    </div>
  );
}
