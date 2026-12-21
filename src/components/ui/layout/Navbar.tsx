'use client';

import { MouseEvent, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { ThemeButton } from '../buttons/ThemeButton';
import { Logo } from '../logo/Logo';
import { NpcCursor } from '../maple/NpcCursor';
import { useUI } from '@/context/UIContext';

const RESUME = '/assets/resume.pdf';

// next/link doesn't scroll for links to the page you're already on: Quests
// again after scrolling up does nothing, and Home from /#quests only drops the
// hash. For those links, scroll to the target (or the top) ourselves.
const scrollIfCurrent = (e: MouseEvent<HTMLAnchorElement>) => {
  const url = new URL(e.currentTarget.href);
  if (url.pathname !== location.pathname) return;
  e.preventDefault();
  if (url.hash !== location.hash) history.pushState(null, '', url.pathname + url.hash);
  if (url.hash) document.getElementById(url.hash.slice(1))?.scrollIntoView();
  else window.scrollTo({ top: 0 });
};

export const Navbar = () => {
  const [open, setOpen] = useState(false);
  const { contentVisible, toggle } = useUI();
  const pathname = usePathname();
  const uiLabel = contentVisible ? 'Hide UI' : 'Show UI';

  return (
    <nav aria-label='Main' className='relative z-40 flex items-center justify-between gap-3 px-3 md:px-6 py-3'>
      <Logo />

      {/* Desktop */}
      <div className='hidden md:flex items-center gap-2'>
        <Link href='/#quests' className='mbtn mbtn-sm' onClick={scrollIfCurrent}>
          Quests
        </Link>
        <Link
          href='/contact'
          className='mbtn mbtn-sm'
          onClick={scrollIfCurrent}
          aria-current={pathname === '/contact' ? 'page' : undefined}
        >
          Contact
        </Link>
        <a href={RESUME} target='_blank' rel='noopener noreferrer' className='mbtn mbtn-sm mbtn-orange'>
          Resume
        </a>
        <button
          type='button'
          onClick={toggle}
          aria-pressed={!contentVisible}
          title='Hide the windows to see the scenery'
          className='mbtn mbtn-sm mbtn-ghost'
        >
          {uiLabel}
        </button>
        <ThemeButton />
      </div>

      {/* Mobile */}
      <div className='md:hidden flex items-center gap-2'>
        <ThemeButton />
        <button
          type='button'
          className='mbtn mbtn-sm'
          aria-expanded={open}
          aria-controls='mobile-menu'
          onClick={() => setOpen(o => !o)}
        >
          {open ? 'Close' : 'Menu'}
        </button>
      </div>

      {open && (
        <div id='mobile-menu' className='mw absolute right-3 top-full w-60 md:hidden'>
          <div className='mw-title'>Menu</div>
          <ul className='p-2 flex flex-col gap-0.5'>
            {[
              { href: '/', label: 'Home' },
              { href: '/#quests', label: 'Quest Log' },
              { href: '/contact', label: 'Contact' },
            ].map(item => (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className='menu-item'
                  aria-current={pathname === item.href ? 'page' : undefined}
                  onClick={e => {
                    setOpen(false);
                    scrollIfCurrent(e);
                  }}
                >
                  <NpcCursor />
                  {item.label}
                </Link>
              </li>
            ))}
            <li>
              <a
                href={RESUME}
                target='_blank'
                rel='noopener noreferrer'
                className='menu-item'
                onClick={() => setOpen(false)}
              >
                <NpcCursor />
                Resume
              </a>
            </li>
            <li>
              <button
                type='button'
                className='menu-item'
                onClick={() => {
                  toggle();
                  setOpen(false);
                }}
              >
                <NpcCursor />
                {uiLabel}
              </button>
            </li>
          </ul>
        </div>
      )}
    </nav>
  );
};
