'use client';

import Image from 'next/image';
import Link from 'next/link';
import { PiChatsCircleFill } from 'react-icons/pi';
import { Window } from '@/components/ui/maple/Window';
import { NpcCursor } from '@/components/ui/maple/NpcCursor';
import { useCharacterLevel } from '@/hooks/useCharacterLevel';

/** NPC chat window: the first thing a visitor "talks" to. */
export const Hero = () => {
  const { level } = useCharacterLevel();

  return (
    <Window title='NPC Chat' icon={<PiChatsCircleFill />}>
      <div className='flex flex-col md:flex-row items-center md:items-start gap-5 md:gap-8'>
        {/* Portrait + name tag */}
        <div className='flex flex-col items-center gap-2 shrink-0'>
          <div className='portrait w-[136px] h-[136px] md:w-[184px] md:h-[184px]'>
            <Image
              src='/assets/me.jpeg'
              alt='Kevin Saephanh'
              width={184}
              height={184}
              priority
              className='w-full h-full object-cover'
            />
          </div>
          <span className='nametag'>Kevin</span>
        </div>

        {/* Dialog */}
        <div className='flex-1 min-w-0 flex flex-col gap-4 text-center md:text-left'>
          <div>
            <h1 className='font-display font-bold text-3xl sm:text-4xl md:text-6xl leading-none'>
              Kevin Saephanh
            </h1>
            <p className='mt-2 flex items-center justify-center md:justify-start gap-2 font-display text-lg md:text-xl'>
              <span className='job-title'>Software Engineer</span>
              <span className='lv-pill'>Lv. {level}</span>
            </p>
          </div>

          <div className='mw-panel p-4 md:p-5 text-left text-sm md:text-base leading-relaxed'>
            <p>
              Hello, traveler! I specialize in{' '}
              <strong>architecting and optimizing distributed systems</strong>. These days I build
              fraud decisioning systems for the Spark Driver app at Walmart Global Tech.
            </p>
            <p className='mt-2'>
              Off the clock: gym, running, MMA, UFC, anime, video games, philosophical sci-fi novels, museums, and occasional volunteer work!
            </p>

            <ul className='mt-4 flex flex-col gap-1' aria-label='What would you like to do?'>
              <li>
                <a
                  className='npc-option'
                  href='/assets/resume.pdf'
                  target='_blank'
                  rel='noopener noreferrer'
                >
                  <NpcCursor />
                  <span>View my resume</span>
                </a>
              </li>
              <li>
                <a className='npc-option' href='#quests'>
                  <NpcCursor />
                  <span>Read my quest log</span>
                </a>
              </li>
              <li>
                <Link className='npc-option' href='/contact'>
                  <NpcCursor />
                  <span>Send me a message</span>
                </Link>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </Window>
  );
};
