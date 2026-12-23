'use client';

import { CSSProperties, useState } from 'react';
import { IconType } from 'react-icons';
import {
  PiBackpackFill,
  PiBookOpenTextFill,
  PiBoxingGloveFill,
  PiGameControllerFill,
  PiBankFill,
  PiSneakerMoveFill,
  PiHandHeartFill,
  PiTicketFill,
  PiTelevisionSimpleFill,
  PiBarbellFill,
} from 'react-icons/pi';
import { Window } from '@/components/ui/maple/Window';

type InvCategory = 'equip' | 'use' | 'etc';
type InvTab = 'all' | InvCategory;
type SlotTone = {
  fg: string;
  top: string;
  bot: string;
  bd: string;
  fgDark: string;
  topDark: string;
  botDark: string;
  bdDark: string;
};

type Hobby = {
  name: string;
  icon: IconType;
  category: InvCategory;
  tone: SlotTone;
  stats: [string, string][];
};

const TONES = {
  crimson: {
    fg: '#a12520',
    top: '#fff2f0',
    bot: '#ffd6d0',
    bd: '#e2a39b',
    fgDark: '#ffaba3',
    topDark: '#472532',
    botDark: '#301a26',
    bdDark: '#753c4c',
  },
  sky: {
    fg: '#13598c',
    top: '#eef8ff',
    bot: '#cde8ff',
    bd: '#8ec0e8',
    fgDark: '#8fd2ff',
    topDark: '#203b5c',
    botDark: '#172942',
    bdDark: '#3c6899',
  },
  amber: {
    fg: '#8a4c06',
    top: '#fff9eb',
    bot: '#ffe4ad',
    bd: '#deb466',
    fgDark: '#ffd27a',
    topDark: '#453520',
    botDark: '#2e2316',
    bdDark: '#7a5d32',
  },
  violet: {
    fg: '#5d268c',
    top: '#f8f0ff',
    bot: '#e3cdfc',
    bd: '#bfa0e0',
    fgDark: '#d6b0ff',
    topDark: '#382754',
    botDark: '#261b3c',
    bdDark: '#62478f',
  },
  emerald: {
    fg: '#176634',
    top: '#edfff3',
    bot: '#c8f5d6',
    bd: '#85d19e',
    fgDark: '#8ee6ab',
    topDark: '#1e3e36',
    botDark: '#152b27',
    bdDark: '#36705f',
  },
  indigo: {
    fg: '#2c398f',
    top: '#f0f2ff',
    bot: '#d2d8ff',
    bd: '#9ca8e8',
    fgDark: '#a8b8ff',
    topDark: '#262f5c',
    botDark: '#1b2242',
    bdDark: '#48579c',
  },
  teal: {
    fg: '#0e615a',
    top: '#ebfffe',
    bot: '#c2f2ee',
    bd: '#7ec9c2',
    fgDark: '#84e8df',
    topDark: '#1c3e45',
    botDark: '#142b33',
    bdDark: '#356d75',
  },
  rose: {
    fg: '#9c2458',
    top: '#fff0f7',
    bot: '#ffd1e6',
    bd: '#e09bb9',
    fgDark: '#ffa6cc',
    topDark: '#47243d',
    botDark: '#30182b',
    bdDark: '#783c66',
  },
} satisfies Record<string, SlotTone>;

const slotStyle = (t: SlotTone) =>
  ({
    '--inv-fg': t.fg,
    '--inv-top': t.top,
    '--inv-bot': t.bot,
    '--inv-bd': t.bd,
    '--inv-fg-dark': t.fgDark,
    '--inv-top-dark': t.topDark,
    '--inv-bot-dark': t.botDark,
    '--inv-bd-dark': t.bdDark,
  }) as CSSProperties;

// Same list as the hero bio, sorted into classic MapleStory inventory tabs.
const HOBBIES: Hobby[] = [
  { name: 'Gym', icon: PiBarbellFill, category: 'equip', tone: TONES.crimson, stats: [['STR', '+15'], ['HP', '+300']] },
  { name: 'Running', icon: PiSneakerMoveFill, category: 'equip', tone: TONES.sky, stats: [['DEX', '+5'], ['Speed', '+10']] },
  { name: 'MMA', icon: PiBoxingGloveFill, category: 'equip', tone: TONES.crimson, stats: [['STR', '+8'], ['Avoid', '+12']] },
  { name: 'UFC', icon: PiTicketFill, category: 'use', tone: TONES.amber, stats: [['Accuracy', '+7'], ['Jump', '+3']] },
  { name: 'Anime', icon: PiTelevisionSimpleFill, category: 'use', tone: TONES.violet, stats: [['LUK', '+7'], ['MP', '+150']] },
  { name: 'Video games', icon: PiGameControllerFill, category: 'use', tone: TONES.emerald, stats: [['DEX', '+9'], ['Accuracy', '+8']] },
  { name: 'Sci-fi novels', icon: PiBookOpenTextFill, category: 'etc', tone: TONES.indigo, stats: [['INT', '+12'], ['Magic ATT', '+6']] },
  { name: 'Museums', icon: PiBankFill, category: 'etc', tone: TONES.teal, stats: [['INT', '+6'], ['MP', '+200']] },
  { name: 'Volunteering', icon: PiHandHeartFill, category: 'etc', tone: TONES.rose, stats: [['LUK', '+10'], ['DEF', '+8']] },
];

const TABS: { id: InvTab; label: string }[] = [
  { id: 'all', label: 'All' },
  { id: 'equip', label: 'Equip' },
  { id: 'use', label: 'Use' },
  { id: 'etc', label: 'Etc' },
];

export const Inventory = () => {
  const [tab, setTab] = useState<InvTab>('all');
  const items = tab === 'all' ? HOBBIES : HOBBIES.filter(h => h.category === tab);

  return (
    <Window id='inventory' title='Inventory' icon={<PiBackpackFill />} titleExtra='Hobbies'>
      <div className='mw-tabs' role='tablist' aria-label='Inventory categories'>
        {TABS.map(({ id, label }) => {
          const count = id === 'all' ? HOBBIES.length : HOBBIES.filter(h => h.category === id).length;
          return (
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
          );
        })}
      </div>

      <ul className='grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5'>
        {items.map(({ name, icon: Icon, tone, stats }) => (
          <li key={name} className='mw-panel flex items-center gap-3 p-2.5'>
            <span className='inv-slot w-14 shrink-0' style={slotStyle(tone)} aria-hidden='true'>
              <Icon size={28} />
            </span>
            <div className='min-w-0'>
              <p className='font-display font-bold leading-tight'>{name}</p>
              <dl className='mt-1 flex flex-wrap gap-x-3 gap-y-0.5 text-xs'>
                {stats.map(([stat, value]) => (
                  <div key={stat} className='flex gap-1'>
                    <dt className='text-mw-muted font-semibold'>{stat}</dt>
                    <dd className='text-mw-accent font-bold'>{value}</dd>
                  </div>
                ))}
              </dl>
            </div>
          </li>
        ))}
      </ul>
    </Window>
  );
};
