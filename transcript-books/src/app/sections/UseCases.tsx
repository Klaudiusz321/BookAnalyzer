// components/UseCases.tsx
import {
  GraduationCap,
  BookOpenCheck,
  Brain,
  Sparkles,
} from "lucide-react";

type CaseProps = {
  label: string;
  title: string;
  tagline: string;
  points: string[];
  Icon: React.ComponentType<{ className?: string }>;
};

export default function UseCases() {
  return (
    <section className="w-full py-16 px-6 text-white">
      <div className="mx-auto max-w-5xl text-center">
        <h2 className="text-3xl md:text-4xl font-extrabold bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
          Use Cases
        </h2>
        <p className="mt-3 text-white/70">
          Transform how you <span className="text-yellow-200/90">read</span>,{" "}
          <span className="text-yellow-200/90">learn</span>, and{" "}
          <span className="text-yellow-200/90">build</span> with books & PDFs.
        </p>
      </div>

      <div className="mx-auto mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-3 max-w-6xl">
        <CaseCard
          label="STUDENTS & LEARNERS"
          title="Your AI Study Partner for Books"
          tagline="Master any subject faster with chapter-aware answers and citations."
          points={[
            "Chapter summaries with page refs (e.g., “see p. 143”).",
            "Ask anything about the book; get precise, sourced replies.",
            "Export notes & key terms to Markdown/CSV.",
          ]}
          Icon={GraduationCap}
        />

        <CaseCard
          label="RESEARCHERS & ACADEMICS"
          title="Literature Review, Simplified"
          tagline="Digest long papers and monographs, compare sections, track claims."
          points={[
            "Auto chapter map + themes & concepts per section.",
            "Cross-paper compare: spot overlaps, contradictions, gaps.",
            "Quotes with context; clean exports for your notes app.",
          ]}
          Icon={Brain}
        />

        <CaseCard
          label="WRITERS & EDITORS"
          title="Structure & Consistency for Manuscripts"
          tagline="See characters, terms, and topics evolve across chapters."
          points={[
            "Character/term tracking and chapter timelines.",
            "Topic heatmap: where themes appear and fade.",
            "Outline generator + rewrite suggestions for clarity.",
          ]}
          Icon={BookOpenCheck}
        />
      </div>
    </section>
  );
}

/* --- card --- */
function CaseCard({ label, title, tagline, points, Icon }: CaseProps) {
  return (
    <div className="rounded-[2rem] border-2 border-white/20 bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 backdrop-blur-xl shadow-2xl shadow-yellow-400/10 p-6 flex flex-col">
      <div className="flex items-start gap-4">
        <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-yellow-400 to-yellow-500 flex items-center justify-center shadow-xl shadow-yellow-400/40 shrink-0">
          <Icon className="w-6 h-6 text-black" />
        </div>
        <div className="min-w-0">
          <p className="text-xs font-semibold tracking-wider text-white/70">
            {label}
          </p>
          <h3 className="mt-1 text-lg font-bold text-white">{title}</h3>
          <p className="mt-1 text-sm text-white/70">{tagline}</p>
        </div>
      </div>

      <ul className="mt-5 space-y-3 text-sm text-white/90">
        {points.map((p) => (
          <li key={p} className="flex items-start gap-2">
            <span className="mt-0.5 inline-flex items-center justify-center w-6 h-6 rounded-lg bg-white/10 border border-white/15 shrink-0">
              <Sparkles className="w-3.5 h-3.5 text-yellow-300" />
            </span>
            <span>{p}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
