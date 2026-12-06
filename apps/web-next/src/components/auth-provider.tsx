"use client";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { api, getToken, setToken } from "@/lib/api";
type User = { id: string; email: string; display_name: string; role: string };
const Auth = createContext<{ user: User | null; loading: boolean; logout: () => void; refresh: () => Promise<void> }>({ user: null, loading: true, logout() {}, async refresh() {} });
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null); const [loading, setLoading] = useState(true);
  async function refresh() { if (!getToken()) { setUser(null); setLoading(false); return; } try { setUser(await api<User>("/auth/me")); } catch { setToken(null); setUser(null); } finally { setLoading(false); } }
  useEffect(() => { refresh(); }, []);
  return <Auth.Provider value={{ user, loading, refresh, logout() { setToken(null); setUser(null); } }}>{children}</Auth.Provider>;
}
export function useAuth() { return useContext(Auth); }
export function Protected({ children }: { children: ReactNode }) {
  const { user, loading, refresh } = useAuth(); const [error, setError] = useState("");
  useEffect(() => {
    if (!loading && !user) {
      api<{access_token:string}>("/auth/guest", {method:"POST"}).then(async result => {setToken(result.access_token); await refresh();}).catch(cause => setError(cause.message));
    }
  }, [loading, user]);
  if (error) return <div className="mx-auto max-w-lg p-10"><h1 className="text-xl font-semibold">The service is unavailable</h1><p className="mt-3">{error}</p><p className="mt-3">The website needs a running LawGuard API. Please try again later or sign in with an existing account.</p><a href="/login" className="mt-4 block text-blue-700 underline">Account sign-in</a></div>;
  if (loading || !user) return <div className="grid min-h-screen place-items-center text-sm text-slate-500">Verifying secure session…</div>;
  return children;
}
