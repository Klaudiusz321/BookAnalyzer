export const LIMITS = {
  free: {
    maxFileMB: 15,          // PDF/EPUB do podglądu
    maxPages: 30,           // ile stron przetworzyć w PREVIEW
    maxPasteChars: 15000,   // ile znaków przy wklejce
    maxUrlChars: 20000,     // po ekstrakcji z URL
    perHourJobs: 5,         // rate limit
  },
  pro: {
    maxFileMB: 100,
    maxPages: 1200,
    maxPasteChars: 200000,
    maxUrlChars: 250000,
    perHourJobs: 60,
  },
} as const;