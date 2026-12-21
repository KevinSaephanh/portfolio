'use client';

import { useState } from 'react';
import { PiMapPinFill, PiScrollFill, PiTrophyFill } from 'react-icons/pi';
import career from '@/data/career.json';
import { Window } from '@/components/ui/maple/Window';

type Quest = (typeof career)[number];
type QuestTab = 'all' | 'active' | 'completed';

const isActive = (q: Quest) => q.date.includes('Current');

const QuestCard = ({ quest }: { quest: Quest }) => {
  const active = isActive(quest);
  const rewards: string[] = quest.rewards;

  return (
    <article className='mw-panel p-4 md:p-5'>
      <div className='flex flex-wrap items-center gap-x-3 gap-y-1'>
        <span className={`chip ${active ? 'chip-progress' : 'chip-done'}`}>
          {active ? 'In progress' : 'Completed'}
        </span>
        <span className='text-xs md:text-sm font-mono text-mw-muted'>{quest.date}</span>
      </div>

      <h3 className='mt-2 font-display font-bold text-xl md:text-2xl leading-tight'>
        {quest.company}
      </h3>
      <p className='flex flex-wrap items-center gap-x-3 gap-y-0.5 text-sm text-mw-muted font-semibold'>
        <span>{quest.title}</span>
        <span className='inline-flex items-center gap-1 font-normal'>
          <PiMapPinFill size={14} aria-hidden='true' />
          {quest.location}
        </span>
      </p>

      <p className='mt-3 text-sm md:text-base leading-relaxed'>{quest.desc}</p>

      {(active || rewards.length > 0) && (
        <div className='mt-3'>
          <p className='mw-label mb-1.5'>Rewards</p>
          {rewards.length > 0 ? (
            <ul className='flex flex-col gap-1'>
              {rewards.map(r => (
                <li key={r} className='reward'>
                  <PiTrophyFill size={14} aria-hidden='true' />
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className='text-sm text-mw-muted italic'>??? Revealed when the quest is complete.</p>
          )}
        </div>
      )}

      <ul className='mt-4 flex flex-wrap gap-1.5' aria-label='Skills used'>
        {quest.tech.map(t => (
          <li key={t} className='mw-tag'>
            {t}
          </li>
        ))}
      </ul>
    </article>
  );
};

export const QuestLog = () => {
  const [tab, setTab] = useState<QuestTab>('all');
  const active = career.filter(isActive);
  const completed = career.filter(q => !isActive(q));

  const tabs: { id: QuestTab; label: string; count: number }[] = [
    { id: 'all', label: 'All', count: career.length },
    { id: 'active', label: 'In Progress', count: active.length },
    { id: 'completed', label: 'Completed', count: completed.length },
  ];

  return (
    <Window
      id='quests'
      title='Quest Log'
      icon={<PiScrollFill />}
      titleExtra={
        <span className='hidden sm:inline'>
          {active.length} in progress · {completed.length} completed
        </span>
      }
    >
      <div className='mw-tabs' role='tablist' aria-label='Filter quests'>
        {tabs.map(({ id, label, count }) => (
          <button
            key={id}
            type='button'
            role='tab'
            aria-selected={tab === id}
            onClick={() => setTab(id)}
            className={`mw-tab ${tab === id ? 'mw-tab-active' : ''}`}
          >
            {label}
            <span className='mw-tab-count'>{count}</span>
          </button>
        ))}
      </div>

      {tab === 'all' ? (
        <>
          <h2 className='mw-label mb-2'>In progress</h2>
          <div className='flex flex-col gap-3'>
            {active.map(q => (
              <QuestCard key={q.company} quest={q} />
            ))}
          </div>

          <h2 className='mw-label mt-6 mb-2'>Completed</h2>
          <div className='flex flex-col gap-3'>
            {completed.map(q => (
              <QuestCard key={q.company} quest={q} />
            ))}
          </div>
        </>
      ) : (
        <div className='flex flex-col gap-3'>
          {(tab === 'active' ? active : completed).map(q => (
            <QuestCard key={q.company} quest={q} />
          ))}
        </div>
      )}
    </Window>
  );
};
