export type ApiError = { error?: { code?: string; message?: string }; detail?: string };
export function getToken() { return typeof window === "undefined" ? null : sessionStorage.getItem("lawguard_token"); }
export function setToken(token: string | null) { if (typeof window === "undefined") return; if (token) sessionStorage.setItem("lawguard_token", token); else sessionStorage.removeItem("lawguard_token"); }
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken(); const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const controller = new AbortController(); const timer = setTimeout(() => controller.abort(), 30_000);
  try {
    const response = await fetch(`/api/v3${path}`, { ...init, headers, signal: controller.signal, cache: "no-store" });
    const payload = await response.json().catch(() => ({})) as ApiError;
    if (!response.ok) throw new Error(payload.error?.message || payload.detail || `Request failed (${response.status})`);
    return payload as T;
  } finally { clearTimeout(timer); }
}
