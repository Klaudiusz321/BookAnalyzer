"use client";

import { useEffect, useRef, useState } from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { signOut } from "@/lib/supbase";
import { LogOut, User as UserIcon, ExternalLink } from "lucide-react";

type Props = {
  avatarUrl?: string | null;
  displayName: string;
};

export default function UserMenu({ avatarUrl, displayName }: Props) {
  const [open, setOpen] = useState(false);
  const btnRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const router = useRouter();

  // zamknij po kliknięciu poza/ESC
  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (!menuRef.current || !btnRef.current) return;
      if (
        !menuRef.current.contains(e.target as Node) &&
        !btnRef.current.contains(e.target as Node)
      ) {
        setOpen(false);
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, []);

  const handleSignOut = async () => {
    await signOut();
    setOpen(false);
    router.push("/");
    router.refresh();
  };

  return (
    <div className="relative">
      {/* trigger */}
      <button
        ref={btnRef}
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-3 px-2 py-1 rounded-lg hover:bg-white/10 focus:outline-none focus:ring-2 focus:ring-yellow-500/60"
        aria-haspopup="menu"
        aria-expanded={open}
      >
        <div className="relative w-9 h-9 rounded-full overflow-hidden ring-2 ring-yellow-500/60">
          {avatarUrl ? (
            <Image src={avatarUrl} alt="Avatar" fill sizes="36px" className="object-cover" />
          ) : (
            <div className="w-9 h-9 bg-neutral-700 flex items-center justify-center text-xs font-semibold">
              {displayName.slice(0, 2).toUpperCase()}
            </div>
          )}
        </div>
        <span className="hidden sm:block text-sm text-white/90">{displayName}</span>
      </button>

      {/* menu */}
      {open && (
        <div
          ref={menuRef}
          role="menu"
          className="absolute right-0 mt-2 w-48 rounded-xl border border-white/10 bg-neutral-900/95 backdrop-blur p-2 shadow-xl shadow-black/30 z-50"
        >
          

         

          <div className="my-1 h-px bg-white/10" />

          <button
            role="menuitem"
            onClick={handleSignOut}
            className="w-full flex items-center gap-2 px-3 py-2 rounded-lg hover:bg-white/10 text-sm text-red-300"
          >
            <LogOut className="w-4 h-4" />
            Sign Out
          </button>
        </div>
      )}
    </div>
  );
}
