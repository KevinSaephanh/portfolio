import { ReactNode } from 'react';
import { Metadata } from 'next';
import { Fredoka, Inter, Press_Start_2P } from 'next/font/google';
import { Footer } from '@/components/ui/layout/Footer';
import { Navbar } from '@/components/ui/layout/Navbar';
import { StatusBar } from '@/components/ui/maple/StatusBar';
import { SceneBackground } from '@/components/ui/scene/SceneBackground';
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

type RootLayoutProps = {
  children: ReactNode;
};

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang='en' suppressHydrationWarning>
      <body
        className={`min-h-screen flex flex-col pb-12 ${inter.className} ${inter.variable} ${fredoka.variable} ${pressStart.variable}`}
        suppressHydrationWarning
      >
        <SceneBackground />
        <Provider>
          <Navbar />
          <main className='w-full flex-1 flex flex-col justify-center relative py-4'>
            {children}
          </main>
          <Footer />
          <StatusBar />
        </Provider>
      </body>
    </html>
  );
}
