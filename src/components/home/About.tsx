'use client';

import Image from 'next/image';
import { motion, useInView, useReducedMotion } from 'framer-motion';
import { useCallback, useEffect, useRef, useState } from 'react';
import { TiltCard } from '@/components/ui/tilt-card/TiltCard';

const fadeIn = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0 },
};

const TITLE = 'Software Engineer';
const NAME = 'Kevin Saephanh';
// Latin + symbols: similar glyph widths keep the big headline from jumping around mid-glitch
const GLITCH_CHARS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ!@#$%&?<>[]{}|~';

export const About = () => {
  // Set after mount so the prerendered HTML can't mismatch once the year changes
  const [yearsOfExp, setYearsOfExp] = useState(6);
  useEffect(() => setYearsOfExp(new Date().getFullYear() - 2020), []);

  const reduceMotion = useReducedMotion();

  // Typewriter for title
  const [displayedTitle, setDisplayedTitle] = useState('');
  useEffect(() => {
    if (reduceMotion) {
      setDisplayedTitle(TITLE);
      return;
    }
    let i = 0;
    const timer = setInterval(() => {
      i++;
      setDisplayedTitle(TITLE.slice(0, i));
      if (i >= TITLE.length) clearInterval(timer);
    }, 80);
    return () => clearInterval(timer);
  }, [reduceMotion]);

  // Glitch effect for name
  const [glitchName, setGlitchName] = useState(NAME);
  const isGlitching = useRef(false);

  const triggerGlitch = useCallback(() => {
    if (isGlitching.current || reduceMotion) return;
    isGlitching.current = true;
    let iterations = 0;
    const interval = setInterval(() => {
      setGlitchName(
        NAME.split('').map((char, i) => {
          if (char === ' ') return ' ';
          if (i < iterations) return NAME[i]; // resolved chars trail behind
          return GLITCH_CHARS[Math.floor(Math.random() * GLITCH_CHARS.length)];
        }).join('')
      );
      iterations += 0.55;
      if (iterations > NAME.length) {
        clearInterval(interval);
        setGlitchName(NAME);
        isGlitching.current = false;
      }
    }, 36);
  }, [reduceMotion]);

  useEffect(() => {
    const t = setTimeout(triggerGlitch, 1200);
    return () => clearTimeout(t);
  }, [triggerGlitch]);

  const skillsRef = useRef(null);
  const skillsInView = useInView(skillsRef, { once: true, amount: 0.2 });

  return (
    <motion.div
      id='about'
      initial={reduceMotion ? false : 'hidden'}
      animate='visible'
      className='flex flex-col gap-4 mt-6 md:mt-12 mb-12 md:mb-16'
    >
      {/* Hero: no entrance animation, so it's visible before JavaScript loads */}
      <TiltCard
        tiltAmount={3}
        className='p-6 md:p-10 flex flex-col md:flex-row items-center gap-6 md:gap-10'
      >
        <div className='neon-ring overflow-hidden shrink-0 w-[140px] h-[140px] md:w-[200px] md:h-[200px]'>
          <Image
            src='/assets/me.jpeg'
            alt='Kevin Saephanh'
            height={200}
            width={200}
            priority
            className='object-cover w-full h-full'
          />
        </div>

        <div className='flex flex-col gap-3 md:gap-4 items-center md:items-start text-center md:text-left'>
          <h1
            aria-label={NAME}
            className='font-rajdhani font-bold text-4xl md:text-6xl leading-none whitespace-nowrap select-none'
            onMouseEnter={triggerGlitch}
          >
            {glitchName}
          </h1>
          <div className='font-mono text-base md:text-xl flex items-center gap-0.5 min-h-[1.5em]'>
            <span className='neon-text'>{displayedTitle}</span>
            <span className='neon-text cursor-blink'>_</span>
          </div>
          <p className='font-mono text-xs md:text-sm dark:text-slate-400 text-slate-500 flex flex-wrap justify-center md:justify-start gap-x-2'>
            <span className='whitespace-nowrap'>{'// '}SWE III @ Walmart Global Tech</span>
            <span className='whitespace-nowrap'>
              <span className='hidden md:inline'>· </span>
              {yearsOfExp}+ years
            </span>
          </p>
          <p className='text-sm md:text-base leading-relaxed dark:text-slate-300 text-slate-700 max-w-2xl'>
            I specialize in{' '}
            <span className='highlight font-semibold'>architecting and optimizing distributed systems</span>.
            {' '}Off the clock: training MMA and hitting the gym, catching UFC cards, watching anime, getting lost in philosophical sci-fi audiobooks, and exploring aquariums and museums whenever I get the chance.
          </p>
          <a
            href='/assets/resume.pdf'
            target='_blank'
            rel='noopener noreferrer'
            className='font-mono text-sm px-4 py-2 md:px-4 md:py-2 rounded border border-teal-600/60 dark:border-teal-400/60 hover:border-teal-400 transition-colors duration-200'
          >
            View resume
          </a>
        </div>
      </TiltCard>

      {/* RPG Skill Tree */}
      <TiltCard variants={fadeIn} transition={{ delay: 0.2 }} tiltAmount={3} className='p-5 md:p-6'>
        <span className='font-mono text-xs dark:text-slate-500 text-slate-400 block mb-3'>
          // skill tree
        </span>
        <div ref={skillsRef} className='grid grid-cols-2 md:grid-cols-3 gap-2 md:gap-3'>
          {[
            { rank: 'S', skill: 'Java / Spring Boot' },
            { rank: 'S', skill: 'Python / FastAPI' },
            { rank: 'A', skill: 'TypeScript / JS' },
            { rank: 'A', skill: 'AWS' },
            { rank: 'B', skill: 'React / Angular' },
            { rank: 'B', skill: 'Go' },
          ].map(({ rank, skill }, index) => {
            const rankStyle =
              rank === 'S'
                ? { color: 'text-amber-500 dark:text-amber-400', glow: '0 0 8px rgba(251,191,36,0.7)' }
                : rank === 'A'
                ? { color: 'text-purple-500 dark:text-purple-400', glow: '0 0 8px rgba(192,132,252,0.7)' }
                : { color: 'text-blue-500 dark:text-blue-400', glow: '0 0 8px rgba(96,165,250,0.7)' };

            return (
              <motion.div
                key={skill}
                initial={reduceMotion ? false : { opacity: 0, x: -10 }}
                animate={reduceMotion || skillsInView ? { opacity: 1, x: 0 } : {}}
                transition={reduceMotion ? { duration: 0 } : { duration: 0.4, delay: index * 0.08 }}
                className='flex items-center gap-3 bento-card px-3 py-2'
              >
                <span
                  className={`font-press-start text-xs ${rankStyle.color} shrink-0 w-4 text-center`}
                  style={{ textShadow: rankStyle.glow }}
                >
                  {rank}
                </span>
                <span className='font-mono text-xs md:text-sm dark:text-slate-300 text-slate-700'>
                  {skill}
                </span>
              </motion.div>
            );
          })}
        </div>
      </TiltCard>
    </motion.div>
  );
};
