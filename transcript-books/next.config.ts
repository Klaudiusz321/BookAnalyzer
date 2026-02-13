import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Allow better-sqlite3 native module on the server side
  serverExternalPackages: ["better-sqlite3"],
  // Remove body size limit for Server Actions (file uploads)
  serverActions: {
    bodySizeLimit: "50mb",
  },
  // Increase body size limit for API routes
  experimental: {
    serverActions: {
      bodySizeLimit: "50mb",
    },
  },
  images: {
    remotePatterns: [
      {
        protocol: "https",
        hostname: "lh3.googleusercontent.com",
        // opcjonalnie: pathname: "/**",
      },
    ],
  },
};

export default nextConfig;
