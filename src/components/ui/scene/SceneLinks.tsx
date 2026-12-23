'use client';

import { CSSProperties } from 'react';
import Link from 'next/link';
import { useUI } from '@/context/UIContext';
import data from '@/data/scene.json';
import { scrollIfCurrent } from '@/utils/scrollIfCurrent';

// The scene is decorative and sits behind the page, so the things in it you can click get a
// real link laid over them, below the windows. Each link covers the sprites it names; their
// places come from the scene manifest.
type Box = { k: string; l: number; t: number; w: number; h: number };
const sprites = (data.layers as { sprites: Box[] }[]).flatMap(l => l.sprites);

/** The box around some sprites, in scene units from the middle and bottom of the screen. */
const around = (...keys: string[]) => {
  const x = (pct: number) => (pct / 100) * (data.w + 2 * data.pad) - data.pad - data.w / 2;
  const y = (pct: number) => (1 - pct / 100) * data.h;
  const parts = sprites.filter(s => keys.includes(s.k));
  return {
    '--l': Math.min(...parts.map(s => x(s.l))),
    '--r': Math.max(...parts.map(s => x(s.l + s.w))),
    '--t': Math.max(...parts.map(s => y(s.t))),
    '--b': Math.min(...parts.map(s => y(s.t + s.h))),
  } as CSSProperties;
};

const LINKS = [
  { id: 'quill', name: 'Quill', hint: 'Open quest log', href: '/#quests', box: around('villager', 'quest', 'villagertag') },
  { id: 'merchant', name: 'Pockets', hint: 'Open inventory', href: '/#inventory', box: around('merchant', 'merchanttag') },
  { id: 'portal', name: 'Portal', hint: 'Contact', href: '/contact', box: around('runes') },
];

export const SceneLinks = () => {
  const { contentVisible, toggle } = useUI();

  return LINKS.map(({ id, name, hint, href, box }) => (
    <Link
      key={id}
      href={href}
      className={`scene-link scene-link-${id} ${contentVisible ? 'scene-link-ui' : ''}`}
      style={box}
      onClick={e => {
        if (!contentVisible) toggle();
        scrollIfCurrent(e);
      }}
    >
      <span className='sr-only'>{name}: </span>
      <span className='scene-link-hint'>{hint}</span>
    </Link>
  ));
};
