// src/sections/transcript.tsx

export default function Reasons() {
  const features = [
    {
      title: "Save Hours of Reading",
      desc: "Turn any book or paper into summaries, highlights, and flashcards in just minutes.",
      icon: "⏱️",
    },
    {
      title: "Study Smarter",
      desc: "Focus on the key insights instead of wasting time on irrelevant details.",
      icon: "🧠",
    },
    {
      title: "Reliable References",
      desc: "Every highlight comes with page numbers, so you always know the source.",
      icon: "📑",
    },
    {
      title: "Learn Anywhere",
      desc: "Upload PDFs or research papers and get study-ready notes instantly — from any device.",
      icon: "📱",
    },
  ];

  return (
    <section className="py-24 text-center">
      <h2 className="text-4xl md:text-6xl font-black mb-16 bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
        Why use <span className="text-yellow-400">Book Analyzer</span>?
        
      </h2>
        
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8 max-w-7xl mx-auto px-6">
        {features.map((f) => (
          <div
            key={f.title}
            className="group rounded-3xl border-2 border-white/20 bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 backdrop-blur-xl p-8 hover:border-yellow-400/40 hover:from-white/15 hover:to-yellow-400/20 transition-all duration-300 transform hover:scale-105 hover:-translate-y-2 shadow-xl shadow-yellow-400/5 hover:shadow-yellow-400/20"
          >
            <div className="text-5xl mb-6 transform group-hover:scale-110 transition-transform duration-300">{f.icon}</div>
            <h3 className="text-2xl font-bold text-white mb-4 group-hover:text-yellow-200 transition-colors duration-300">{f.title}</h3>
            <p className="text-white/80 text-base leading-relaxed group-hover:text-white transition-colors duration-300">{f.desc}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
