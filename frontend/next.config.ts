import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  // 生产用静态导出（由 serve.py 托管），cacheComponents 与 export 互斥故关闭
  output: "export",
  images: { unoptimized: true },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
