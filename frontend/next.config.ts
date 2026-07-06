import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // 代理 API 请求到后端
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: "http://localhost:8000/api/:path*",
      },
    ];
  },
};

export default nextConfig;
