import React, { useRef } from 'react';
import career from '@/data/career.json';
import { Badge } from '../ui/badge/Badge';
import { motion, useInView, useReducedMotion } from 'framer-motion';
import { TiltCard } from '@/components/ui/tilt-card/TiltCard';
import { useGlitchText } from '@/hooks/useGlitchText';

export const Career = () => {
  // With reduced motion, entries render in place instead of fading in
  const reduceMotion = useReducedMotion();
  const lineRef = useRef(null);
  const lineInView = useInView(lineRef, { once: true, amount: 0.1 });
  const titleRef = useRef(null);
  const titleInView = useInView(titleRef, { once: true, amount: 1 });
  const { display: glitchTitle, triggerGlitch } = useGlitchText('Work Experience', titleInView);

  return (
    <div id='career' className='mb-4 md:mb-6'>
      <h3 className='section-title' ref={titleRef} onMouseEnter={triggerGlitch}>{glitchTitle}</h3>
      <ul className='relative mt-6 pb-2 md:pb-0'>
        {/* Vertical neon timeline line */}
        <motion.div
          ref={lineRef}
          className='absolute left-[4px] top-2 bottom-0 w-px'
          style={{
            background: 'linear-gradient(to bottom, rgba(45,212,191,0.7), rgba(45,212,191,0.1) 85%, transparent)',
            transformOrigin: 'top',
          }}
          initial={reduceMotion ? false : { scaleY: 0 }}
          animate={lineInView ? { scaleY: 1 } : { scaleY: 0 }}
          transition={{ duration: 1.2, ease: 'easeOut' }}
        />

        {career.map(({ date, title, company, desc, tech }, key) => (
          <motion.li
            initial={reduceMotion ? false : { opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.4, delay: key * 0.12 }}
            key={key}
            className='relative pl-8 pb-6 last:pb-2'
          >
            {/* Timeline dot */}
            <div className='timeline-dot absolute left-0 top-[6px]' />

            {/* Card */}
            <TiltCard className='p-4 md:p-5' tiltAmount={5}>
              <div className='flex justify-between items-start flex-wrap gap-1 mb-1'>
                <h4 className='font-rajdhani font-bold text-lg md:text-xl leading-tight highlight'>{company}</h4>
                <span className='font-mono text-sm dark:text-slate-400 text-slate-500'>{date}</span>
              </div>
              <span className='font-mono text-xs md:text-sm dark:text-slate-400 text-slate-500 block mb-2'>
                // {title}
              </span>
              <p className='text-sm md:text-base leading-relaxed dark:text-slate-300 text-slate-700'>{desc}</p>
              <ul className='pt-3 flex flex-row flex-wrap'>
                {tech.map((t, i) => (
                  <Badge
                    text={t}
                    key={i}
                    colorStyles='text-xs border border-teal-600/40 dark:border-teal-400/30 text-teal-800 dark:text-teal-200 bg-teal-500/5'
                  />
                ))}
              </ul>
            </TiltCard>
          </motion.li>
        ))}
      </ul>
    </div>
  );
};
