'use client';

import { useEffect, useState } from 'react';
import { useTheme } from 'next-themes';
import { FaMoon, FaSun } from 'react-icons/fa6';

/** Day (light) / Night (dark) toggle. */
export const ThemeButton = () => {
  const [mounted, setMounted] = useState(false);
  const { resolvedTheme, setTheme } = useTheme();

  useEffect(() => setMounted(true), []);

  const isNight = mounted && resolvedTheme === 'dark';
  const label = isNight ? 'Switch to day' : 'Switch to night';

  return (
    <button
      type='button'
      className='mbtn mbtn-sm mbtn-ghost'
      aria-label={label}
      title={label}
      onClick={() => setTheme(isNight ? 'light' : 'dark')}
    >
      {isNight ? <FaMoon aria-hidden='true' /> : <FaSun aria-hidden='true' className='text-amber-300' />}
      <span className='hidden lg:inline'>{isNight ? 'Night' : 'Day'}</span>
    </button>
  );
};
