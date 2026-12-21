'use client';

import { useEffect, useState } from 'react';
import { AnimatePresence, motion, useReducedMotion } from 'framer-motion';
import { useCharacterLevel } from '@/hooks/useCharacterLevel';

type GaugeProps = {
  label: string;
  kind: 'hp' | 'mp' | 'exp';
  pct: number;
  text?: string;
  className?: string;
  decorative?: boolean;
};

const Gauge = ({ label, kind, pct, text, className = '', decorative }: GaugeProps) => (
  <div className={`items-center gap-1.5 flex-1 min-w-0 ${className}`}>
    <span className='gauge-label'>{label}</span>
    <div
      className={`bar bar-${kind} flex-1`}
      {...(decorative
        ? { 'aria-hidden': true }
        : {
            role: 'progressbar',
            'aria-label': label,
            'aria-valuemin': 0,
            'aria-valuemax': 100,
            'aria-valuenow': Math.round(pct),
          })}
    >
      <span style={{ width: `${pct}%` }} />
      {text && <em>{text}</em>}
    </div>
  </div>
);

/** Fixed bottom HUD. Clicking the level plays a LEVEL UP! burst. */
export const StatusBar = () => {
  const { level, exp } = useCharacterLevel();
  const reduceMotion = useReducedMotion();
  const [burst, setBurst] = useState(0);

  useEffect(() => {
    if (!burst) return;
    const t = setTimeout(() => setBurst(0), 1600);
    return () => clearTimeout(t);
  }, [burst]);

  return (
    <>
      <div className='status-bar fixed bottom-0 inset-x-0 z-40 h-12 flex items-center gap-3 md:gap-5 px-3 md:px-5'>
        <button
          type='button'
          onClick={() => setBurst(b => b + 1)}
          className='flex items-baseline gap-1 shrink-0 rounded focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#ffd84a]'
          aria-label={`Level ${level}`}
          title='Level up?'
        >
          <span className='lv-label'>LV.</span>
          <span className='lv-num'>{level}</span>
        </button>

        <div className='hidden sm:flex flex-col leading-tight shrink-0'>
          <span className='text-[13px] font-bold text-white'>Kevin Saephanh</span>
          <span className='text-[11px] text-slate-300'>Software Engineer</span>
        </div>

        <div className='flex-1 flex items-center gap-3 min-w-0 max-w-3xl'>
          <Gauge label='HP' kind='hp' pct={100} decorative className='hidden md:flex' />
          <Gauge label='MP' kind='mp' pct={100} decorative className='hidden md:flex' />
          <Gauge
            label='EXP'
            kind='exp'
            pct={exp ?? 0}
            text={exp === null ? '' : `${exp.toFixed(2)}%`}
            className='flex'
          />
        </div>
      </div>

      <AnimatePresence>
        {burst > 0 && (
          <motion.div
            key={burst}
            role='status'
            className='fixed inset-x-0 bottom-24 z-50 flex justify-center pointer-events-none'
            initial={reduceMotion ? { opacity: 1 } : { opacity: 0, y: 30, scale: 0.6 }}
            animate={reduceMotion ? { opacity: 1 } : { opacity: 1, y: -10, scale: 1 }}
            exit={reduceMotion ? { opacity: 0 } : { opacity: 0, y: -60 }}
            transition={{ type: 'spring', stiffness: 260, damping: 16 }}
          >
            <span className='levelup'>LEVEL UP!</span>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
};
