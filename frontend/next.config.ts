import type { NextConfig } from "next";
import { PHASE_DEVELOPMENT_SERVER } from "next/constants";

const BACKEND = process.env.BACKEND_URL ?? "http://localhost:8000";

export default function config(phase: string): NextConfig {
  // In development the API is proxied. The build is plain files that the backend serves itself.
  if (phase === PHASE_DEVELOPMENT_SERVER) {
    return {
      rewrites: async () => [{ source: "/api/:path*", destination: `${BACKEND}/api/:path*` }],
    };
  }
  return { output: "export", trailingSlash: true };
}
