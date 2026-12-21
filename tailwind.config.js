module.exports = {
  content: ['./src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        // MapleStory-style UI tokens (defined in globals.scss; change with day/night)
        mw: {
          text: 'var(--mw-text)',
          muted: 'var(--mw-muted)',
          accent: 'var(--mw-accent)',
          link: 'var(--mw-link)',
        },
      },
      fontFamily: {
        display: ['var(--font-display)', 'system-ui', 'sans-serif'],
        'press-start': ['var(--font-pixel)', 'monospace'],
      },
    },
  },
  plugins: [],
  darkMode: 'class',
};
