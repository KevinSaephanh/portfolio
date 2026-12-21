'use client';

import { PiStarFourFill } from 'react-icons/pi';
import { Window } from '@/components/ui/maple/Window';
import { useCharacterLevel } from '@/hooks/useCharacterLevel';

export const CharacterStats = ({ className = '' }: { className?: string }) => {
  const { level, exp } = useCharacterLevel();

  const rows: [string, string][] = [
    ['Name', 'Kevin Saephanh'],
    ['Job', 'Software Engineer III'],
    ['Level', String(level)],
    ['Guild', 'Walmart Global Tech'],
    ['Specialty', 'Distributed systems'],
    ['Training', 'M.S. CS, Georgia Tech'],
  ];

  return (
    <Window title='Character Stats' icon={<PiStarFourFill />} className={className}>
      <dl className='mw-panel'>
        {rows.map(([label, value]) => (
          <div key={label} className='stat-row'>
            <dt className='mw-label'>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>

      <div className='mt-auto pt-4'>
        <div className='flex justify-between mb-1'>
          <span className='mw-label'>EXP to Lv. {level + 1}</span>
          <span className='text-xs font-semibold tabular-nums'>
            {exp === null ? '' : `${exp.toFixed(2)}%`}
          </span>
        </div>
        <div
          className='bar bar-exp'
          role='progressbar'
          aria-label={`Experience toward level ${level + 1}`}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={exp === null ? undefined : Math.round(exp)}
        >
          <span style={{ width: `${exp ?? 0}%` }} />
        </div>
        <p className='mt-2 text-xs text-mw-muted'>One level per year of experience since 2020.</p>
      </div>
    </Window>
  );
};
