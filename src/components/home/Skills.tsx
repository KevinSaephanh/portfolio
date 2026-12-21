import { CSSProperties } from 'react';
import { IconType } from 'react-icons';
import { FaAws, FaJava } from 'react-icons/fa';
import { PiBookBookmarkFill, PiDatabaseFill } from 'react-icons/pi';
import {
  SiGo,
  SiPython,
  SiReact,
  SiRust,
  SiTypescript,
} from 'react-icons/si';
import { Window } from '@/components/ui/maple/Window';

type SkillTone = { fg: string; top: string; mid: string; bot: string; bd: string };

const TONES = {
  crimson: { fg: '#8f2414', top: '#fff2ee', mid: '#ffc4b4', bot: '#f5886c', bd: '#b84228' },
  azure: { fg: '#174885', top: '#eef7ff', mid: '#b8dcff', bot: '#70b4f8', bd: '#2c6cb8' },
  indigo: { fg: '#2d2d8a', top: '#f2f1ff', mid: '#cbc6ff', bot: '#968ef8', bd: '#4d46b2' },
  amber: { fg: '#7a3e00', top: '#fffaf0', mid: '#ffe1a1', bot: '#ffc95a', bd: '#b77519' },
  cyan: { fg: '#0c5c75', top: '#ecfcff', mid: '#a8ecfa', bot: '#56d2ec', bd: '#1c88a8' },
  teal: { fg: '#0f5e52', top: '#ebfffb', mid: '#a4f0e2', bot: '#52d4be', bd: '#1e8a78' },
  violet: { fg: '#5a2382', top: '#faf0ff', mid: '#e2bdfc', bot: '#be80f2', bd: '#7c3eb0' },
  emerald: { fg: '#165e2d', top: '#eefff2', mid: '#b0f0c2', bot: '#64d686', bd: '#268a46' },
} satisfies Record<string, SkillTone>;

const toneStyle = (t: SkillTone) =>
  ({
    '--si-fg': t.fg,
    '--si-top': t.top,
    '--si-mid': t.mid,
    '--si-bot': t.bot,
    '--si-bd': t.bd,
  }) as CSSProperties;

const SKILLS: { name: string; desc: string; icon: IconType; tone: SkillTone }[] = [
  {
    name: 'Java / Spring Boot',
    desc: 'High-throughput services, JVM & concurrency',
    icon: FaJava,
    tone: TONES.crimson,
  },
  {
    name: 'Python / FastAPI',
    desc: 'Backend APIs, tooling & automation',
    icon: SiPython,
    tone: TONES.azure,
  },
  {
    name: 'Go',
    desc: 'Control planes, gRPC & OTel pipelines',
    icon: SiGo,
    tone: TONES.teal,
  },
  {
    name: 'Rust',
    desc: 'Cluster schedulers & Linux cgroup agents',
    icon: SiRust,
    tone: TONES.violet,
  },
  {
    name: 'SQL / NoSQL',
    desc: 'Query tuning, indexing & hot-key fixes',
    icon: PiDatabaseFill,
    tone: TONES.emerald,
  },
  {
    name: 'AWS / Kubernetes',
    desc: 'Cloud infra, containers & Grafana/OTel',
    icon: FaAws,
    tone: TONES.amber,
  },
  {
    name: 'TypeScript / JS',
    desc: 'Full-stack web apps & Node/NestJS APIs',
    icon: SiTypescript,
    tone: TONES.indigo,
  },
  {
    name: 'React / Angular',
    desc: 'Interactive UIs & ops dashboards',
    icon: SiReact,
    tone: TONES.cyan,
  },
];

export const Skills = ({ className = '' }: { className?: string }) => (
  <Window title='Skills' icon={<PiBookBookmarkFill />} className={className}>
    <ul className='grid grid-cols-1 sm:grid-cols-2 gap-2.5 my-auto'>
      {SKILLS.map(({ name, desc, icon: Icon, tone }) => (
        <li key={name} className='mw-panel flex items-center gap-3 p-2.5'>
          <span className='skill-icon' style={toneStyle(tone)} aria-hidden='true'>
            <Icon size={20} />
          </span>
          <div className='min-w-0'>
            <p className='font-display font-bold text-sm leading-tight truncate'>{name}</p>
            <p className='mt-0.5 text-xs text-mw-muted leading-snug'>{desc}</p>
          </div>
        </li>
      ))}
    </ul>
  </Window>
);
