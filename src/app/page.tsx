'use client';

import { motion } from 'framer-motion';
import { Career } from '@/components/home/Career';
import { About } from '@/components/home/About';
import { useUI } from '@/context/UIContext';

export default function Home() {
  const { contentVisible } = useUI();

  return (
    <div className='h-full'>
      <div
        className='fixed inset-0 -z-[2] bg-cover bg-center pointer-events-none'
        style={{ backgroundImage: "url('/assets/anime-rpg-landscape.jpg')" }}
      />

      <motion.div
        className='fixed inset-0 -z-[1] bg-white/70 dark:bg-black pointer-events-none'
        animate={{ opacity: contentVisible ? 0.6 : 0 }}
        transition={{ duration: 0.6, ease: 'easeInOut' }}
      />

      <motion.div
        animate={{ opacity: contentVisible ? 1 : 0 }}
        transition={{ duration: 0.5, ease: 'easeInOut' }}
        style={{ pointerEvents: contentVisible ? 'auto' : 'none' }}
      >
        <div className='relative w-full md:w-4/5 mx-auto px-4'>
          <About />
          <Career />
        </div>
      </motion.div>
    </div>
  );
}
