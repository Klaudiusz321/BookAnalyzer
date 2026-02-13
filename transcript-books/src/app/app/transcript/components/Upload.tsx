"use client";

import { supabase } from "@/lib/supbase";
import { useState, useCallback, useRef } from "react";
import { Upload as UploadIcon, FileText, CheckCircle2, AlertCircle, Loader2 } from "lucide-react";

type Props = {
  onUpload: (file: File, token: string) => void;
}

export default function Upload({ onUpload }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const validateFile = (selectedFile: File): boolean => {
    if (selectedFile.type !== "application/pdf") {
      setError("Only PDF files are allowed");
      return false;
    }
    const maxSize = 200 * 1024 * 1024; // 200MB
    if (selectedFile.size > maxSize) {
      setError("File size exceeds 200MB limit");
      return false;
    }
    setError(null);
    return true;
  };

  const handleFileChange = useCallback(async (selectedFile: File | null) => {
    if (!selectedFile) return;

    if (!validateFile(selectedFile)) {
      setFile(null);
      return;
    }

    setFile(selectedFile);
    setIsUploading(true);

    // Get Supabase token
    const { data: { session } } = await supabase.auth.getSession();

    if (!session?.access_token) {
      setError("Not authenticated. Please log in.");
      setIsUploading(false);
      return;
    }

    // Call parent with file and token
    onUpload(selectedFile, session.access_token);
    setIsUploading(false);
  }, [onUpload]);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) {
      handleFileChange(droppedFile);
    }
  }, [handleFileChange]);

  const handleClick = () => {
    fileInputRef.current?.click();
  };

  return (
    <div className="w-full">
      {/* Upload Area */}
      <div
        onClick={handleClick}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`
          relative group cursor-pointer transition-all duration-500
          ${isDragging ? 'scale-[1.02]' : 'hover:scale-[1.01]'}
        `}
      >
        {/* Glow Effect */}
        <div className={`
          absolute inset-0 rounded-3xl transition-all duration-500
          ${isDragging 
            ? 'bg-gradient-to-r from-yellow-400 to-yellow-500 blur-xl opacity-50' 
            : 'bg-gradient-to-r from-yellow-400/30 to-yellow-500/30 blur-xl opacity-0 group-hover:opacity-30'
          }
        `} />

        {/* Main Card */}
        <div className={`
          relative overflow-hidden rounded-3xl
          backdrop-blur-xl bg-zinc-900/50
          border-2 transition-all duration-500
          ${isDragging 
            ? 'border-yellow-400 shadow-2xl shadow-yellow-400/30' 
            : 'border-zinc-800 group-hover:border-yellow-400/50'
          }
        `}>
          {/* Animated Border Gradient */}
          <div className={`
            absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500
            bg-gradient-to-r from-yellow-400/10 via-yellow-500/10 to-yellow-400/10
            animate-gradient-x
          `} />

          {/* Content */}
          <div className="relative p-12 text-center space-y-6">
            {/* Icon */}
            <div className="flex justify-center">
              <div className={`
                relative p-6 rounded-2xl transition-all duration-500
                ${isDragging 
                  ? 'bg-gradient-to-br from-yellow-400 to-yellow-500 scale-110 rotate-3' 
                  : 'bg-gradient-to-br from-yellow-400/20 to-yellow-500/20 group-hover:scale-105'
                }
              `}>
                {isUploading ? (
                  <Loader2 className="w-12 h-12 text-yellow-400 animate-spin" />
                ) : (
                  <UploadIcon className={`
                    w-12 h-12 transition-colors duration-300
                    ${isDragging ? 'text-black' : 'text-yellow-400'}
                  `} />
                )}
                
                {/* Pulse Ring */}
                <div className={`
                  absolute inset-0 rounded-2xl border-2 border-yellow-400
                  transition-opacity duration-500
                  ${isDragging ? 'opacity-100 animate-ping' : 'opacity-0'}
                `} />
              </div>
            </div>

            {/* Text */}
            <div className="space-y-3">
              <h3 className="text-2xl font-bold bg-gradient-to-r from-white to-yellow-200 bg-clip-text text-transparent">
                {isDragging ? 'Drop your file here' : 'Upload PDF Document'}
              </h3>
              <p className="text-zinc-400">
                {isUploading 
                  ? 'Preparing your document...' 
                  : 'Drag and drop or click to browse • Max 200MB'
                }
              </p>
            </div>

            {/* File Info or CTA */}
            {file && !isUploading ? (
              <div className="inline-flex items-center gap-3 px-6 py-3 rounded-full bg-green-500/10 border border-green-500/30">
                <CheckCircle2 className="w-5 h-5 text-green-400" />
                <div className="text-left">
                  <p className="text-sm font-semibold text-green-300">{file.name}</p>
                  <p className="text-xs text-green-400/70">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
                </div>
              </div>
            ) : !isUploading && (
              <div className="flex items-center justify-center gap-2 text-sm text-zinc-500">
                <FileText className="w-4 h-4" />
                <span>PDF only</span>
              </div>
            )}
          </div>

          {/* Progress Bar */}
          {isUploading && (
            <div className="absolute bottom-0 left-0 right-0 h-1 bg-zinc-800 overflow-hidden">
              <div className="h-full bg-gradient-to-r from-yellow-400 to-yellow-500 animate-shimmer" />
            </div>
          )}
        </div>
      </div>

      {/* Error Message */}
      {error && (
        <div className="mt-4 p-4 rounded-2xl bg-red-500/10 border border-red-500/30 backdrop-blur-sm animate-fadeIn">
          <div className="flex items-center gap-3">
            <AlertCircle className="w-5 h-5 text-red-400 flex-shrink-0" />
            <p className="text-sm text-red-300">{error}</p>
          </div>
        </div>
      )}

      {/* Hidden Input */}
      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf"
        onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
        className="hidden"
      />
    </div>
  );
}