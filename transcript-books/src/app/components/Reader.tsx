// import { ReaderNav } from "./ui/arrows";

interface Highlight { id: string; page: number; text: string; }


interface ReaderProps {
  file?: string;              // URL/id PDF/EPUB
  currentPage?: number;       // do podświetlenia
  onRequestJump?: (page: number) => void; // klik w miniaturę
  highlights?: Highlight[];
  className?: string;
  height?: number | string;   // np. "78vh"
}

export default function Reader({ 
  file, 
  currentPage = 1, 
  onRequestJump, 
  highlights = [], 
  className = '', 
  height 
}: ReaderProps) {
  // Mock data dla UI
  const totalPages = 15;
  const title = "Research Paper Title";
  
  return (
    <div 
      className={`relative rounded-3xl border-2 border-white/20 bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 backdrop-blur-xl p-6 shadow-2xl shadow-yellow-400/10 ${className}`}
      style={{ height: height ?? "78vh" }}
    >
      <div className="h-full">
        {!file ? (
          /* Pusty stan */
          <div className="h-full grid place-items-center text-zinc-400">
            
          </div>
        ) : (
          <>
            {/* Header wewnątrz */}
            <div className="text-base text-white/80 mb-4 font-medium">
              {title} • {totalPages} pages
            </div>

            {/* Mini TOC / paginacja */}
            <div className="flex flex-wrap gap-3 mb-4">
              {Array.from({ length: totalPages }, (_, i) => i + 1).map((pageNum) => (
                <button
                  key={pageNum}
                  onClick={() => onRequestJump?.(pageNum)}
                  className={`px-3 py-2 rounded-xl border-2 border-white/20 text-sm hover:bg-gradient-to-r hover:from-yellow-400/20 hover:to-yellow-500/20 hover:border-yellow-400/40 transition-all duration-300 hover:scale-105 ${
                    pageNum === currentPage
                      ? 'bg-gradient-to-r from-yellow-400 to-yellow-500 text-black border-yellow-400 font-bold'
                      : 'text-white/80 hover:text-white'
                  }`}
                >
                  {pageNum}
                </button>
              ))}
            </div>

            {/* Strony (placeholders) */}
            <div className="space-y-6 mb-8">
              {Array.from({ length: totalPages }, (_, i) => i + 1).map((pageNum) => (
                <div
                  key={pageNum}
                  className={`relative rounded-2xl bg-gradient-to-br from-black/50 via-black/40 to-yellow-400/5 border-2 border-white/20 p-4 cursor-pointer transition-all duration-300 hover:scale-[1.02] hover:border-yellow-400/40 ${
                    pageNum === currentPage ? 'ring-2 ring-yellow-400/50 border-yellow-400/60' : ''
                  }`}
                  onClick={() => onRequestJump?.(pageNum)}
                >
                  {/* Numer strony (badge) */}
                  <div className="absolute top-3 right-3 text-xs px-3 py-1 rounded-full bg-gradient-to-r from-yellow-400 to-yellow-500 text-black font-bold">
                    {pageNum}
                  </div>

                  {/* Page content placeholder */}
                  <div className="text-white/80 text-sm space-y-3 pr-10">
                    <div className="h-4 bg-white/10 rounded-lg w-full"></div>
                    <div className="h-4 bg-white/8 rounded-lg w-4/5"></div>
                    <div className="h-4 bg-white/6 rounded-lg w-3/4"></div>
                    <div className="h-4 bg-white/10 rounded-lg w-5/6"></div>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </div>
      
      {/* Strzałki na SAMYM dole poza scroll area */}
      <div className="absolute bottom-4 left-4 right-4">
        {/* <ReaderNav /> */}
      </div>
    </div>
  );
}
