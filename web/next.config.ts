import type { NextConfig } from "next";

const config: NextConfig = {
  // The browser talks only to this site, so the sign-in cookie works without extra rules.
  async rewrites() {
    const api = process.env.API_URL ?? "http://localhost:8000";
    return [{ source: "/api/:path*", destination: `${api}/api/:path*` }];
  },
  // Claude can take a while on a hard file. The default limit is 30 seconds.
  experimental: { proxyTimeout: 200_000 },
};

export default config;
