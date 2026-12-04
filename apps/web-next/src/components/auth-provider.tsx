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
  const { user, loading } = useAuth(); const router = useRouter(); const path = usePathname();
  useEffect(() => { if (!loading && !user) router.replace(`/login?next=${encodeURIComponent(path)}`); }, [loading, user, path, router]);
  if (loading || !user) return <div className="grid min-h-screen place-items-center text-sm text-slate-500">Verifying secure session…</div>;
  return children;
}
