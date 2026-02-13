"use client";

import { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence, easeOut } from "framer-motion";
import type { SummaryLike } from "@/lib/api";

type Props = {
  /** Funkcja, która zwróci SummaryLike (premium albo free) */
  loader: () => Promise<SummaryLike>;
  /** Opcjonalny klucz, który identyfikuje „ten sam” run (by nie dublować w Strict Mode) */
  runKey?: string;
};

const containerVariants = {
  hidden: { opacity: 0, y: 8 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { stiffness: 70, damping: 16, mass: 0.7 },
  },
};

const listVariants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.05, delayChildren: 0.05 } },
};

const itemVariants = {
  hidden: { opacity: 0, y: 6, filter: "blur(2px)" as any },
  visible: {
    opacity: 1,
    y: 0,
    filter: "blur(0px)" as any,
    transition: { duration: 0.25, ease: easeOut },
  },
};

export default function Display({ loader, runKey }: Props) {
  const [data, setData] = useState<SummaryLike | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  // Guard przed podwójnym uruchomieniem (React Strict Mode)
  const startedKeyRef = useRef<string | null>(null);

  useEffect(() => {
    const key = runKey ?? "default";
    if (startedKeyRef.current === key) return;
    startedKeyRef.current = key;

    setLoading(true);
    setError(null);
    setData(null);

    loader()
      .then((res) => setData(res))
      .catch((e: any) => setError(e?.message ?? "Request failed"))
      .finally(() => setLoading(false));
  }, [loader, runKey]);

  if (loading && !data) return <LoadingCard />;
  if (error) return <ErrorCard error={error} />;
  if (!data) return null;

  const sections: string[] = Array.isArray((data.section_summaries as any)?.[0])
    ? (data.section_summaries as string[][]).map((sec) => sec.join(" "))
    : (data.section_summaries as string[] | undefined) ?? [];

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="relative text-white w-full mx-auto"
    >
      <div className="pointer-events-none absolute -inset-8 rounded-[2rem] blur-3xl opacity-30 bg-gradient-to-br from-yellow-300/20 via-yellow-500/10 to-transparent" />

      <div className="relative space-y-6">
        <motion.div
          variants={containerVariants}
          className="rounded-3xl border border-white/15 bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/5 backdrop-blur-xl p-6"
        >
          <GradientTitle>Summary</GradientTitle>
          <p className="leading-relaxed text-white/90 whitespace-pre-line">
            {data.summary_text}
          </p>
        </motion.div>

        <motion.div
          variants={containerVariants}
          className="rounded-3xl border border-white/15 bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/5 backdrop-blur-xl p-6"
        >
          <GradientTitle>Section summaries</GradientTitle>
          <motion.ul
            variants={listVariants}
            initial="hidden"
            animate="visible"
            className="list-disc list-inside space-y-2"
          >
            <AnimatePresence>
              {sections.map((s, i) => (
                <motion.li
                  key={i}
                  variants={itemVariants}
                  exit={{ opacity: 0, y: -4, transition: { duration: 0.2 } }}
                >
                  {s}
                </motion.li>
              ))}
            </AnimatePresence>
          </motion.ul>
        </motion.div>
      </div>
    </motion.div>
  );
}

/* ---- karty stanu ---- */

function LoadingCard() {
  return (
    <div className="relative w-full mx-auto">
      <div className="pointer-events-none absolute -inset-6 rounded-3xl blur-2xl opacity-40 bg-gradient-to-br from-yellow-300/20 via-yellow-400/10 to-transparent" />
      <div className="relative rounded-3xl border border-white/15 bg-white/5 p-6">
        <div className="flex items-center gap-2 mb-4">
          <div className="h-3 w-3 rounded-full bg-yellow-400 animate-pulse" />
          <p className="text-zinc-300">Uploading & summarizing…</p>
        </div>
        <div className="space-y-3">
          <ShimmerLine className="w-5/6" />
          <ShimmerLine className="w-11/12" />
          <ShimmerLine className="w-2/3" />
        </div>
        <div className="mt-6 h-2 w-full overflow-hidden rounded-full bg-white/10">
          <motion.div
            className="h-full bg-gradient-to-r from-yellow-300 to-yellow-500"
            initial={{ x: "-100%" }}
            animate={{ x: ["-100%", "0%", "0%"] }}
            transition={{ duration: 1.6, ease: "easeInOut", repeat: Infinity, repeatDelay: 0.4 }}
          />
        </div>
      </div>
    </div>
  );
}

function ErrorCard({ error }: { error: string }) {
  return (
    <motion.div variants={containerVariants} initial="hidden" animate="visible" className="relative w-full mx-auto">
      <div className="pointer-events-none absolute -inset-6 rounded-3xl blur-2xl opacity-30 bg-gradient-to-br from-red-400/30 to-transparent" />
      <div className="relative rounded-3xl border border-red-400/30 bg-red-400/10 p-6">
        <p className="text-red-300 font-medium">Error</p>
        <p className="text-red-200/90 mt-1">{error}</p>
      </div>
    </motion.div>
  );
}

/* ---- helpers ---- */

function ShimmerLine({ className = "" }: { className?: string }) {
  return (
    <div className={`relative h-3 rounded-full overflow-hidden bg-white/10 ${className}`}>
      <motion.div
        className="absolute inset-0 -translate-x-full bg-gradient-to-r from-transparent via-white/50 to-transparent"
        animate={{ x: ["-100%", "100%"] }}
        transition={{ duration: 1.2, repeat: Infinity, ease: "easeInOut" }}
      />
    </div>
  );
}

function GradientTitle({ children }: { children: React.ReactNode }) {
  return (
    <h2 className="text-xl md:text-2xl font-extrabold tracking-tight mb-3">
      <span className="bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
        {children}
      </span>
    </h2>
  );
}

