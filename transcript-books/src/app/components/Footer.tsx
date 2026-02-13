import React from 'react';

const scrollToSection = (sectionId: string) => {
  const section = document.getElementById(sectionId);
  if (section) {
    section.scrollIntoView({ behavior: 'smooth' });
  }
};

export default function Footer() {
  return (
    <footer className="text-white py-20 px-6 border-t-2 border-white/20 relative">
      <div className="max-w-7xl mx-auto relative z-10">
        {/* Main footer content */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-12 mb-16">
          {/* Brand section */}
          <div className="md:col-span-2">
            <div className="flex items-center space-x-4 mb-8">
              <div className="w-12 h-12 bg-gradient-to-br from-yellow-400 to-yellow-500 rounded-2xl flex items-center justify-center shadow-lg shadow-yellow-400/30">
                <span className="text-black font-black text-xl">T</span>
              </div>
              <h3 className="text-3xl font-black bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">TranscriptBooks</h3>
            </div>
            <p className="text-white/90 mb-8 max-w-md leading-relaxed text-lg font-medium">
              Transform your documents into actionable insights with AI-powered analysis. 
              Save hours on research and focus on what matters most.
            </p>
            <div className="flex space-x-6">
              {['twitter', 'linkedin', 'github'].map((social) => (
                <a
                  key={social}
                  href="#"
                  className="w-12 h-12 bg-gradient-to-br from-white/20 to-white/10 hover:from-yellow-400 hover:to-yellow-500 hover:text-black rounded-xl flex items-center justify-center transition-all duration-300 transform hover:scale-110 hover:-translate-y-1 shadow-lg hover:shadow-yellow-400/30"
                >
                  <span className="sr-only">{social}</span>
                  <div className="w-6 h-6 bg-current rounded"></div>
                </a>
              ))}
            </div>
          </div>

          {/* Quick links */}
          <div>
            <h4 className="text-2xl font-bold mb-6 text-yellow-400">Product</h4>
            <ul className="space-y-4">
              {[
                { label: 'Home', id: 'hero' },
                { label: 'Chat Demo', id: 'chat-demo' },
                { label: 'Upload', id: 'upload' },
                { label: 'Use Cases', id: 'use-cases' },
                { label: 'FAQ', id: 'faq' }
              ].map((item) => (
                <li key={item.id}>
                  <button
                    onClick={() => scrollToSection(item.id)}
                    className="text-white/80 hover:text-yellow-400 transition-all duration-300 text-left text-lg font-medium hover:translate-x-2"
                  >
                    {item.label}
                  </button>
                </li>
              ))}
            </ul>
          </div>

                  
        </div>

        {/* Bottom section */}
        <div className="pt-10 border-t-2 border-white/20">
          <div className="flex flex-col md:flex-row justify-between items-center">
            <div className="flex items-center space-x-8 text-base">
              <a href="#" className="text-white/80 hover:text-yellow-400 transition-colors duration-300 font-medium">
                Privacy Policy
              </a>
              <span className="text-white/50 text-2xl">•</span>
              <a href="#" className="text-white/80 hover:text-yellow-400 transition-colors duration-300 font-medium">
                Terms of Service
              </a>
              <span className="text-white/50 text-2xl">•</span>
              <a href="#" className="text-white/80 hover:text-yellow-400 transition-colors duration-300 font-medium">
                Contact
              </a>
            </div>
          </div>
          
          <div className="mt-10 text-center">
            <p className="text-white/70 text-base font-medium">
              © 2025 TranscriptBooks. All rights reserved.
            </p>
          </div>
        </div>
      </div>
    </footer>
  );
}
