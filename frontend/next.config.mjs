const nextConfig = {
  async rewrites() { return [{ source: '/api/:path*', destination: `${process.env.BACKEND_URL || 'http://backend:8000'}/:path*` }]; },
};
export default nextConfig;
