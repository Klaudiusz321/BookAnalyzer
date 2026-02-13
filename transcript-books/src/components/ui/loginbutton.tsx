'use client';
import { supabase } from "@/lib/supbase"

export default function LoginButton(){
    async function handleLogin(){
        await supabase.auth.signInWithOAuth({
            provider:"google",
            options:{
                redirectTo: `${window.location.origin}/auth/callback`,
            },
        });
    }

return(
    <button 
    onClick={handleLogin}
    className=''>
        Sign in with Google
    </button>
);

}

