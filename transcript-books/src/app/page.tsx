'use client';

import React, { useState } from 'react';
import Header from './components/Header';
import Hero from './sections/Hero';
import Transcript from './sections/Transcript'
import Pricing from './sections/Pricing';
import UseCases from './sections/UseCases';





import FAQ from './sections/FAQ';
import Footer from './components/Footer';

type AppState = 'hero' | 'processing' | 'results';

export default function Home() {
  const [appState, setAppState] = useState<AppState>('hero');
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);

  const handleFileUpload = (file: File) => {
    setUploadedFile(file);
    setAppState('processing');
    
    // Simulate processing time
    setTimeout(() => {
      setAppState('results');
    }, 8000); // 8 seconds for demo
  };

  
  const handleUploadFromHeader = () => {
    // Scroll to hero section or trigger file upload
    if (appState === 'hero') {
      const fileInput = document.createElement('input');
      fileInput.type = 'file';
      fileInput.accept = '.pdf,.epub,.txt';
      fileInput.onchange = (e) => {
        const target = e.target as HTMLInputElement;
        if (target.files && target.files[0]) {
          handleFileUpload(target.files[0]);
        }
      };
      fileInput.click();
    } else {
      setAppState('hero');
      setUploadedFile(null);
    }
  };

  return (
    <div className="min-h-screen bg-black relative">
      {/* Enhanced global golden gradient background */}
      <div className="fixed inset-0 bg-gradient-to-br from-yellow-400/8 via-black via-30% to-yellow-600/12 pointer-events-none"></div>
      <div className="fixed inset-0 bg-[radial-gradient(ellipse_at_top_left,_var(--tw-gradient-stops))] from-yellow-400/15 via-transparent via-50% to-transparent pointer-events-none"></div>
      <div className="fixed inset-0 bg-[radial-gradient(ellipse_at_bottom_right,_var(--tw-gradient-stops))] from-yellow-500/10 via-transparent via-60% to-transparent pointer-events-none"></div>
      <div className="fixed inset-0 bg-[linear-gradient(135deg,transparent_0%,yellow-400/3_50%,transparent_100%)] pointer-events-none"></div>
      
      <div className="relative z-10">
        <Header onUpload={handleUploadFromHeader} />
      
      {appState === 'hero' && (
        <>
          <Hero />
          <UseCases />
          <Transcript />
        
          <Pricing />
          <FAQ />
        </>
      )}
      
      
      
     
      <Footer />
      </div>
    </div>
  );
}
