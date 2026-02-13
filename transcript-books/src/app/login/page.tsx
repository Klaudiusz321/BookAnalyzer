"use client";
import LoginButton from "@/components/ui/loginbutton";

export default function LoginPage() {
  return (
    <div className="min-h-screen flex items-center justify-center relative">
      <div className="max-w-md w-full mx-auto px-6">
        <div className="bg-gradient-to-br from-white/10 via-white/5 to-yellow-400/10 rounded-3xl border-2 border-white/20 backdrop-blur-xl p-12 shadow-2xl shadow-yellow-400/10">
          {/* Header */}
          <div className="text-center mb-8">
            <h1 className="text-4xl font-black mb-4 bg-gradient-to-r from-white via-yellow-200 to-yellow-400 bg-clip-text text-transparent">
              Sign In
            </h1>
            <p className="text-white/80 text-lg">
              Welcome back to BookAnalyzer
            </p>
          </div>

          {/* Login Button */}
          <div className="flex justify-center">
            <LoginButton />
          </div>

          {/* Footer */}
          <div className="mt-8 text-center">
            <p className="text-white/60">
              Don't have an account?{" "}
              <a 
                href="/register" 
                className="text-yellow-400 hover:text-yellow-300 font-semibold transition-colors duration-300"
              >
                Sign up here
              </a>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
