'use client';

import React, { useState } from 'react';
import {
  BookOpen,
  Upload,
  Timer,
  ShieldCheck,
  FileText,
  Globe,
  MessageSquare,
  ScanLine,
  Database,
  Zap,
  Lock,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';

type Cat = 'General' | 'Uploading' | 'Features' | 'Privacy' | 'Billing';

type FaqItem = {
  q: string;
  a: React.ReactNode;
  cat: Cat;
  icon: React.ReactNode;
};

const faqData: FaqItem[] = [
  {
    q: 'What can I analyze?',
    a: (
      <>
        PDF and EPUB books, research papers, and public web articles (via URL) or pasted excerpts.
        Free preview runs on a limited portion of the content; full analysis unlocks chapters, highlights,
        flashcards, and citations.
      </>
    ),
    cat: 'General',
    icon: <BookOpen className="w-5 h-5 text-black" />,
  },
  {
    q: 'Which file formats & limits are supported?',
    a: (
      <>
        <b>Files:</b> PDF / EPUB (recommended). <b>Free preview</b>: up to ~<b>15 MB</b> and ~<b>30 pages</b> processed.
        <br />
        <b>URL preview:</b> up to ~<b>20 000</b> characters of extracted text. <b>Paste preview:</b> up to ~<b>15 000</b> characters.
        Larger documents are gated to the full analysis.
      </>
    ),
    cat: 'Uploading',
    icon: <Upload className="w-5 h-5 text-black" />,
  },
  {
    q: 'How long does analysis take?',
    a: (
      <>
        Free preview returns a summary quickly (usually seconds to ~2 min). Full analysis depends on length/quality:
        short papers finish in ~1–3 min; long books can take longer, especially if OCR is needed.
        The job status updates live in your library.
      </>
    ),
    cat: 'General',
    icon: <Timer className="w-5 h-5 text-black" />,
  },
  {
    q: 'How do citations & page numbers work?',
    a: (
      <>
        We split the book into chunks with page ranges and reference them when answering.
        For PDFs you get precise <b>page citations</b>. For EPUB or web articles, we provide chapter/section
        references when available.
      </>
    ),
    cat: 'Features',
    icon: <FileText className="w-5 h-5 text-black" />,
  },
  {
    q: 'Can I analyze links from the web?',
    a: (
      <>
        Yes — paste a public URL and we’ll extract the main text for preview (subject to the free limit).
        For very long pages or PDFs behind links, switch to full analysis.
      </>
    ),
    cat: 'Uploading',
    icon: <Globe className="w-5 h-5 text-black" />,
  },
  {
    q: 'Does it work with scanned PDFs?',
    a: (
      <>
        If your PDF is image-only, we run OCR during the full analysis phase. OCR may increase processing time
        and slightly affect accuracy, but citations are still attached to pages when possible.
      </>
    ),
    cat: 'Uploading',
    icon: <ScanLine className="w-5 h-5 text-black" />,
  },
  {
    q: 'How does the chat with my book work?',
    a: (
      <>
        The chat uses retrieval-augmented generation: your question searches relevant chunks,
        then the model answers and attaches quotes with page refs. It won’t invent pages —
        answers are grounded in your document.
      </>
    ),
    cat: 'Features',
    icon: <MessageSquare className="w-5 h-5 text-black" />,
  },
  {
    q: 'Is my data private?',
    a: (
      <>
        Yes. Files are processed securely and tied to your account.
        We use database row-level security and you can delete your data anytime from the library.
        Free preview doesn’t store your document persistently.
      </>
    ),
    cat: 'Privacy',
    icon: <ShieldCheck className="w-5 h-5 text-black" />,
  },
  {
    q: 'What gets stored after full analysis?',
    a: (
      <>
        The original file (optional, for re-processing), extracted text chunks (for search/chat),
        summaries and flashcards. All access is restricted to your user.
      </>
    ),
    cat: 'Privacy',
    icon: <Database className="w-5 h-5 text-black" />,
  },
  {
    q: 'What’s included in the free preview?',
    a: (
      <>
        A quick global summary and section highlights on a limited slice (pages/characters cap).
        To unlock chapter map, full highlights, flashcards and unlimited Q&amp;A, start full analysis.
      </>
    ),
    cat: 'Billing',
    icon: <Zap className="w-5 h-5 text-black" />,
  },
  {
    q: 'Do I need an account?',
    a: (
      <>
        No for preview. Yes for full analysis, saving to your library, chat history, and exports.
      </>
    ),
    cat: 'General',
    icon: <Lock className="w-5 h-5 text-black" />,
  },
  {
    q: 'Can I export results?',
    a: (
      <>
        Yes — summaries (TXT/Markdown), highlights (JSON), flashcards (CSV for Anki), or a combined ZIP.
      </>
    ),
    cat: 'Features',
    icon: <FileText className="w-5 h-5 text-black" />,
  },
];

const categories: Cat[] = ['General', 'Uploading', 'Features', 'Privacy', 'Billing'];

export default function FAQ() {
  const [openIndex, setOpenIndex] = useState<number | null>(0);
  const [activeCat, setActiveCat] = useState<Cat | 'All'>('All');

  const items = faqData.filter((i) => activeCat === 'All' || i.cat === activeCat);

  return (
    <section id="faq" className="py-24 relative">
      <div className="max-w-6xl mx-auto px-6 relative z-10">
        {/* Header */}
        <div className="text-center mb-12">
          <div className="inline-flex items-center px-6 py-2 bg-gradient-to-r from-yellow-400 to-yellow-500 rounded-full mb-6 shadow-lg shadow-yellow-400/30">
            <span className="text-sm font-bold text-black">❓ FAQ • Book Analyzer</span>
          </div>
          <h2 className="text-4xl md:text-6xl font-black mb-4 bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
            Everything about how it works
          </h2>
          <p className="text-white/80 max-w-3xl mx-auto">
            Free preview on a slice of your content. Full analysis unlocks chapters, citations, and chat.
          </p>
        </div>

        {/* Category pills */}
        <div className="flex flex-wrap items-center justify-center gap-2 mb-10">
          <Pill active={activeCat === 'All'} onClick={() => setActiveCat('All')}>All</Pill>
          {categories.map((c) => (
            <Pill key={c} active={activeCat === c} onClick={() => setActiveCat(c)}>
              {c}
            </Pill>
          ))}
        </div>

        {/* List */}
        <div className="space-y-6">
          {items.map((faq, index) => {
            const isOpen = openIndex === index;
            return (
              <div
                key={`${faq.q}-${index}`}
                className={cn(
                  'group bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 rounded-[2rem] border-2 border-white/20 shadow-2xl shadow-yellow-400/5 backdrop-blur-xl transition-all duration-300 overflow-hidden',
                  isOpen ? 'hover:shadow-yellow-400/40' : 'hover:shadow-yellow-400/20'
                )}
              >
                <button
                  className="w-full px-6 sm:px-8 py-6 text-left flex items-center gap-4"
                  onClick={() => setOpenIndex(isOpen ? null : index)}
                  aria-expanded={isOpen}
                >
                  <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-yellow-400 to-yellow-500 flex items-center justify-center shadow-md shadow-yellow-400/40 shrink-0">
                    {faq.icon}
                  </div>
                  <div className="flex-1">
                    <div className="flex items-center gap-3">
                      <h3 className="text-lg md:text-xl font-bold bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
                        {faq.q}
                      </h3>
                      <span className="text-xs px-2 py-0.5 rounded-full bg-white/10 border border-white/15 text-white/70">
                        {faq.cat}
                      </span>
                    </div>
                  </div>
                  <div
                    className={cn(
                      'w-9 h-9 rounded-full flex items-center justify-center border border-white/20 transition-all',
                      isOpen
                        ? 'bg-yellow-400 text-black rotate-45'
                        : 'bg-white/5 text-white/80 group-hover:bg-yellow-400 group-hover:text-black'
                    )}
                    aria-hidden
                  >
                    +
                  </div>
                </button>

                {isOpen && (
                  <div className="px-6 sm:px-8 pb-6">
                    <div className="pt-5 border-t-2 border-white/15">
                      <div className="text-white/90 leading-relaxed">
                        {faq.a}
                      </div>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>

        
      </div>
    </section>
  );
}

function Pill({ active, onClick, children }: { active: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      onClick={onClick}
      className={cn(
        'px-3.5 py-2 rounded-xl border text-sm transition-all',
        active
          ? 'bg-gradient-to-br from-yellow-400 to-yellow-500 text-black border-yellow-300/60 shadow-md shadow-yellow-400/30'
          : 'bg-white/5 text-white/80 border-white/15 hover:bg-white/10'
      )}
    >
      {children}
    </button>
  );
}
