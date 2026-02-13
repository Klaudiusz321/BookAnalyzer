"use client";
import React from "react";

export default function Input() {
  return (
    <div className="w-full flex items-center justify-center">
      <label
        htmlFor="file-upload"
        className="flex flex-col items-center justify-center w-[500px] h-[250px] 
                   border-2 border-dashed border-yellow-400/40 rounded-3xl 
                   bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 backdrop-blur-xl 
                   hover:from-white/15 hover:via-white/8 hover:to-yellow-400/15 hover:border-yellow-400/60 
                   transition-all duration-300 cursor-pointer transform hover:scale-105 hover:-translate-y-2 
                   shadow-2xl shadow-yellow-400/10 hover:shadow-yellow-400/20"
      >
        <svg
          className="w-16 h-16 mb-6 text-yellow-400 transition-all duration-300 group-hover:scale-110"
          fill="none"
          stroke="currentColor"
          strokeWidth={2}
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6h.1a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
          />
        </svg>
        <p className="text-white font-bold text-xl mb-2">Click to upload or drag & drop</p>
        <p className="text-lg text-yellow-200/80 font-medium">PDF, EPUB, DOCX (max 10MB)</p>
        <input id="file-upload" type="file" className="hidden" />
      </label>
    </div>
  );
}
