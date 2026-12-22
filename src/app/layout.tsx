import { ReactNode } from 'react';
import { Metadata } from 'next';
import { Fredoka, Inter, Press_Start_2P } from 'next/font/google';
import Script from 'next/script';
import { Footer } from '@/components/ui/layout/Footer';
import { Navbar } from '@/components/ui/layout/Navbar';
import { StatusBar } from '@/components/ui/maple/StatusBar';
import { SceneBackground } from '@/components/ui/scene/SceneBackground';
import { SceneLinks } from '@/components/ui/scene/SceneLinks';
import Provider from './provider';
import '@/app/styles/globals.scss';
import '@/app/styles/scene.scss';

const inter = Inter({ subsets: ['latin'], variable: '--font-body' });
const fredoka = Fredoka({ subsets: ['latin'], variable: '--font-display' });
const pressStart = Press_Start_2P({
  weight: '400',
  subsets: ['latin'],
  variable: '--font-pixel',
});

const DESCRIPTION =
  'Software engineer specializing in distributed systems and backend performance.';

export const metadata: Metadata = {
  metadataBase: new URL('https://kevinsaephanh.com'),
  title: 'Kevin Saephanh | Software Engineer',
  description: DESCRIPTION,
  openGraph: {
    title: 'Kevin Saephanh | Software Engineer',
    description: DESCRIPTION,
    type: 'website',
    url: 'https://kevinsaephanh.com/',
    siteName: 'Kevin Saephanh',
    images: {
      url: '/assets/og.jpg',
      width: 1200,
      height: 630,
      alt: 'Kevin Saephanh, Software Engineer',
    },
  },
};

// React listens for every event type on the document, animationiteration included. While any
// animationiteration listener exists, Chrome wakes the main thread every frame for each of the
// scene's ~100 looping CSS animations (measured: ~95 ms of main-thread work per second, vs ~7
// without). Nothing here uses that event, so this runs before React and skips registering it.
const SKIP_ANIMATION_ITERATION = `(() => {
  const add = EventTarget.prototype.addEventListener;
  EventTarget.prototype.addEventListener = function (type, ...rest) {
    if (type === 'animationiteration') return;
    return add.call(this, type, ...rest);
  };
})();`;

type RootLayoutProps = {
  children: ReactNode;
};

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang='en' suppressHydrationWarning>
      <head>
        <Script id='skip-animation-iteration' strategy='beforeInteractive'>
          {SKIP_ANIMATION_ITERATION}
        </Script>
      </head>
      <body
        className={`min-h-screen flex flex-col pb-12 ${inter.className} ${inter.variable} ${fredoka.variable} ${pressStart.variable}`}
        suppressHydrationWarning
      >
        <SceneBackground />
        <Provider>
          <Navbar />
          <SceneLinks />
          {/* The empty margins let clicks through to the scene links (see main > * in globals.scss) */}
          <main className='w-full flex-1 flex flex-col justify-center relative py-4 pointer-events-none'>
            {children}
          </main>
          <Footer />
          <StatusBar />
        </Provider>
      </body>
    </html>
  );
}
