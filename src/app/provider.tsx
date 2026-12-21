'use client';

import { ReactNode } from 'react';
import { ThemeProvider } from 'next-themes';
import { MotionConfig } from 'framer-motion';
import { Terminal } from '@/components/ui/terminal/Terminal';
import { UIProvider } from '@/context/UIContext';

type Props = {
  children?: ReactNode;
};

export default function Provider({ children }: Props) {
  return (
    <ThemeProvider attribute='class'>
      <MotionConfig reducedMotion='user'>
        <UIProvider>
          <Terminal />
          {children}
        </UIProvider>
      </MotionConfig>
    </ThemeProvider>
  );
}
