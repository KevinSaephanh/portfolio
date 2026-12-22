const nextConfig = {
  // Scene art is requested with a version tag that changes with the art (scripts/draw-scene.py)
  async headers() {
    return [
      {
        source: '/assets/scene/:path*',
        headers: [{ key: 'Cache-Control', value: 'public, max-age=31536000, immutable' }],
      },
    ];
  },
  sassOptions: {
    silenceDeprecations: ['legacy-js-api'],
  },
  images: {
    unoptimized: true,
  },
};

export default nextConfig;
