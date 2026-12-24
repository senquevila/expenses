import type { NextConfig } from "next";

const allowedDevOrigins = process.env.ALLOWED_DEV_ORIGINS
  ? process.env.ALLOWED_DEV_ORIGINS.split(",")
  : [];

const nextConfig: NextConfig = {
  allowedDevOrigins,
  output: "export", // `next build` -> static files in out/, served by Django
  trailingSlash: true, // /loans -> out/loans/index.html
};

export default nextConfig;
