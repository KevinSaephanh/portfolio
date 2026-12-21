'use client';

import { Hero } from '@/components/home/Hero';
import { CharacterStats } from '@/components/home/CharacterStats';
import { Skills } from '@/components/home/Skills';
import { QuestLog } from '@/components/home/QuestLog';
import { Inventory } from '@/components/home/Inventory';
import { useUI } from '@/context/UIContext';

export default function Home() {
  const { contentVisible } = useUI();

  return (
    <div
      aria-hidden={!contentVisible}
      className={`mx-auto w-full max-w-5xl px-3 md:px-6 flex flex-col gap-5 md:gap-6 transition-opacity duration-500 ${
        contentVisible ? 'opacity-100' : 'opacity-0 pointer-events-none'
      }`}
    >
      <Hero />
      <div className='grid grid-cols-1 lg:grid-cols-12 gap-5 md:gap-6 items-stretch'>
        <CharacterStats className='lg:col-span-5' />
        <Skills className='lg:col-span-7' />
      </div>
      <QuestLog />
      <Inventory />
    </div>
  );
}
