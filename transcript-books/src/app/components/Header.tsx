// components/Header.tsx
"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { useUserLite } from "@/hooks/useUserLite";
import { signInWithGoogle } from "@/lib/supbase"; 
import UserMenu from "./login/UserMenu";

interface HeaderProps {
  onUpload: () => void;
}

export default function Header({ onUpload }: HeaderProps) {
  const router = useRouter();
  const { user, loading } = useUserLite();

  const scrollToSection = (sectionId: string) => {
    const section = document.getElementById(sectionId);
    if (section) section.scrollIntoView({ behavior: "smooth" });
  };

  const avatarUrl =
    (user?.user_metadata as any)?.avatar_url ||
    (user?.user_metadata as any)?.picture ||
    undefined;

  const displayName =
    (user?.user_metadata as any)?.name ||
    (user?.email?.split("@")[0] ?? "User");

  return (
    <header className="w-full backdrop-blur-xl border-b-2 border-white/20 py-6 px-6 sticky top-0 z-50 shadow-2xl shadow-yellow-400/10">
      <div className="max-w-7xl mx-auto flex items-center justify-between">
        {/* Logo */}
        <div className="flex items-center">
          <div className="flex items-center space-x-4">
            <div className="w-12 h-12 bg-gradient-to-br from-yellow-400 to-yellow-500 rounded-2xl flex items-center justify-center shadow-lg shadow-yellow-400/30">
              <span className="text-black font-black text-xl">T</span>
            </div>
            <h1 className="text-3xl font-black bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
              BookAnalyzer
            </h1>
          </div>
        </div>

        {/* Nav */}
        <nav className="hidden md:flex items-center space-x-2">
          {[
            { label: "Home", id: "hero" },
            { label: "Chat Demo", id: "chat-demo" },
            { label: "Upload", id: "upload" },
            { label: "Use Cases", id: "use-cases" },
            { label: "FAQ", id: "faq" },
          ].map((item) => (
            <button
              key={item.id}
              onClick={() => scrollToSection(item.id)}
              className="text-white hover:text-black hover:bg-gradient-to-r hover:from-yellow-400 hover:to-yellow-500 px-6 py-3 rounded-xl font-semibold transition-all duration-300 hover:scale-105 hover:shadow-lg hover:shadow-yellow-400/20"
            >
              {item.label}
            </button>
          ))}
        </nav>

        {/* Actions */}
        <div className="flex items-center space-x-4">
          {loading ? (
            <div className="h-10 w-24 rounded-xl bg-white/10 animate-pulse" />
          ) : !user ? (
            <>
              <button
                onClick={() => router.push("/register")}
                className="bg-gradient-to-r from-yellow-400 to-yellow-500 text-black hover:from-yellow-500 hover:to-yellow-600 border-2 border-yellow-400 px-8 py-3 rounded-xl font-bold transition-all duration-300 shadow-lg shadow-yellow-400/30 transform hover:-translate-y-1 hover:scale-105"
              >
                Sign Up
              </button>
              <button
                onClick={() => signInWithGoogle("/app")}
                className="text-white hover:text-black hover:bg-gradient-to-r hover:from-yellow-400 hover:to-yellow-500 px-6 py-3 rounded-xl font-semibold transition-all duration-300 hover:scale-105"
              >
                Sign In
              </button>
            </>
          ) : (
            <>
              <button
                onClick={() => router.push("/app")}
                className="bg-gradient-to-r from-yellow-400 to-yellow-500 text-black hover:from-yellow-500 hover:to-yellow-600 border-2 border-yellow-400 px-6 py-3 rounded-xl font-bold transition-all duration-300 shadow-lg shadow-yellow-400/30 transform hover:-translate-y-1 hover:scale-105"
              >
                Open App
              </button>

              {/* Avatar + dropdown */}
              <UserMenu avatarUrl={avatarUrl ?? null} displayName={displayName} />
            </>
          )}
        </div>
      </div>
    </header>
  );
}
