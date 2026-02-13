import { useAccountPlan } from "@/app/api/chat/useAccountlan";
import { useAuth } from "@/app/auth/Auth/AuthProvider";
import { useEffect } from "react";
import { useRouter } from "next/navigation";



export default function BuyPremium (){
  const { loading, user } = useAuth();  
  const router = useRouter();
    
  useEffect(() => {
    if (!loading && !user) router.replace("/");
  }, [loading, user, router]);
    
    const { plan, loading: planLoading } = useAccountPlan();
    const handleUpgrade = async () => {
    
    router.push("/app/pricing"); 
  };
    if (loading) {
    return (
      <div className="min-h-screen grid place-items-center text-white/80">
        Checking session…
      </div>
    );
  }
  if (!user) return null;

    return(
            <div className="mx-3 mt-2 rounded-xl border border-yellow-300/30 bg-gray-500/5 p-3">
                <p className="text-sm text-white/80">
                  Plan:&nbsp;
                  <span className="font-semibold">
                    {planLoading ? "…" : (plan === "premium" ? "Premium" : "Free")}
                  </span>
                </p>
                <button
                  onClick={handleUpgrade}
                  className="mt-3 w-full rounded-xl border border-yellow-400/50 bg-white/5 px-4 py-2 text-center text-sm font-semibold text-yellow-300 hover:bg-yellow-400/10 hover:border-yellow-300/70 transition shadow-[0_0_14px_rgba(168,85,247,.25)]"
                >
                  Upgrade ✨
                </button>
                 <div className="px-4 py-2 border-t">
            <p className="text-sm font-medium truncate">{user?.email}</p>
            <p className="text-xs text-muted-foreground">
              {planLoading ? "Checking plan…" : `Plan: ${plan ?? "free"}`}
            </p>
          </div>
              </div>
              
    );
}