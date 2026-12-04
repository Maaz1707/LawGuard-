import type { NextConfig } from "next";
const scriptPolicy = process.env.NODE_ENV === "development" ? "script-src 'self' 'unsafe-inline' 'unsafe-eval'" : "script-src 'self' 'unsafe-inline'";
const nextConfig: NextConfig = {
  output: "standalone", poweredByHeader: false,
  async rewrites() { const backend = process.env.LAWGUARD_API_INTERNAL_URL || "http://127.0.0.1:3001"; return [{ source: "/api/v3/:path*", destination: `${backend}/api/v3/:path*` }]; },
  async headers() { return [{ source: "/(.*)", headers: [
    { key: "X-Content-Type-Options", value: "nosniff" }, { key: "X-Frame-Options", value: "DENY" },
    { key: "Referrer-Policy", value: "no-referrer" }, { key: "Permissions-Policy", value: "camera=(), geolocation=(), microphone=(self)" },
    { key: "Content-Security-Policy", value: `default-src 'self'; ${scriptPolicy}; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'` }
  ] }]; }
};
export default nextConfig;
