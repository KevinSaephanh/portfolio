'use client';

import { useState, useRef, useEffect, KeyboardEvent } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { useRouter } from 'next/navigation';

type Line = { role: 'input' | 'output'; text: string | string[] };

const COMMANDS: Record<string, string | string[]> = {
  help: [
    'Available commands:',
    '  whoami         — who is this guy?',
    '  ls             — list sections',
    '  cat resume.txt — skills summary',
    '  sudo hire-me   — make the call',
    '  clear          — clear terminal',
    '  exit           — close terminal',
  ],
  whoami: 'Software Engineer. Builder. Gamer. Currently @ Walmart Global Tech.',
  ls: 'stats/  skills/  quests/  inventory/  contact/',
  'cat resume.txt': [
    'Kevin Saephanh — Software Engineer III @ Walmart Global Tech',
    '─────────────────────────────────',
    'Languages : Java, Python, Go, Rust, TypeScript, SQL',
    'Backend   : Spring Boot, FastAPI, Node.js, Kafka, Redis',
    'Frontend  : React, Angular',
    'Cloud     : AWS, Docker, Kubernetes, Grafana, Prometheus',
    'Databases : PostgreSQL, MongoDB',
    '─────────────────────────────────',
    'Open to full-time opportunities.',
  ],
};

export const Terminal = () => {
  const [open, setOpen] = useState(false);
  const [lines, setLines] = useState<Line[]>([
    { role: 'output', text: 'Type "help" for available commands.' },
  ]);
  const [input, setInput] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const router = useRouter();

  useEffect(() => {
    if (open) {
      const t = setTimeout(() => inputRef.current?.focus(), 50);
      return () => clearTimeout(t);
    }
  }, [open]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [lines]);

  const processCommand = (raw: string) => {
    const cmd = raw.trim().toLowerCase();
    if (!cmd) return;

    const inputLine: Line = { role: 'input', text: raw.trim() };

    if (cmd === 'clear') {
      setLines([]);
      setInput('');
      return;
    }

    if (cmd === 'exit') {
      setLines(prev => [...prev, inputLine]);
      setInput('');
      setTimeout(() => setOpen(false), 300);
      return;
    }

    if (cmd === 'sudo hire-me') {
      setLines(prev => [
        ...prev,
        inputLine,
        {
          role: 'output',
          text: [
            '[sudo] password for recruiter: ••••••••',
            'Access granted. Redirecting to /contact...',
          ],
        },
      ]);
      setInput('');
      setTimeout(() => router.push('/contact'), 1200);
      return;
    }

    const response = COMMANDS[cmd];
    const outputLine: Line = response
      ? { role: 'output', text: response }
      : { role: 'output', text: `bash: ${raw.trim()}: command not found` };

    setLines(prev => [...prev, inputLine, outputLine]);
    setInput('');
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') processCommand(input);
    if (e.key === 'Escape') setOpen(false);
  };

  return (
    <>
      {/* Collapsed: a "Chat" button above the status bar */}
      <AnimatePresence>
        {!open && (
          <motion.button
            key='toggle'
            type='button'
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            transition={{ type: 'spring', stiffness: 320, damping: 28 }}
            onClick={() => setOpen(true)}
            aria-label='Open chat terminal'
            className='fixed bottom-16 left-4 z-[45] hidden md:inline-flex mbtn mbtn-sm mbtn-ghost'
          >
            Chat &gt;_
          </motion.button>
        )}
      </AnimatePresence>

      {/* Expanded: Maple-style chat box */}
      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: 24, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 24, scale: 0.95 }}
            transition={{ type: 'spring', stiffness: 320, damping: 28 }}
            className='chat-box fixed bottom-16 left-4 z-[45] hidden md:flex flex-col w-[400px] h-[300px] rounded-md overflow-hidden'
          >
            <div className='chat-head flex items-end justify-between px-2 pt-1.5 shrink-0'>
              <div className='flex gap-1' aria-hidden='true'>
                {['All', 'Party', 'Buddy', 'Guild'].map((t, i) => (
                  <span key={t} className={`chat-tab ${i === 0 ? 'chat-tab-active' : ''}`}>
                    {t}
                  </span>
                ))}
              </div>
              <button
                type='button'
                onClick={() => setOpen(false)}
                aria-label='Close chat'
                className='text-white/80 hover:text-white px-1 pb-1 text-lg leading-none'
              >
                ×
              </button>
            </div>

            <div className='chat-log flex-1 overflow-y-auto scrollbar mx-2 mt-2 px-3 py-2 font-mono text-[13px] space-y-0.5'>
              {lines.map((line, i) => (
                <div key={i}>
                  {line.role === 'input' ? (
                    <p className='chat-you'>
                      <b>You :</b> {line.text as string}
                    </p>
                  ) : (
                    (Array.isArray(line.text) ? line.text : [line.text]).map((t, j) => (
                      <p key={j} className='chat-out whitespace-pre-wrap'>
                        {t}
                      </p>
                    ))
                  )}
                </div>
              ))}
              <div ref={bottomRef} />
            </div>

            <div className='chat-input-row flex items-center gap-2 m-2 px-2 py-1.5 shrink-0'>
              <span className='mw-label shrink-0 select-none'>To All</span>
              <input
                ref={inputRef}
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                spellCheck={false}
                autoComplete='off'
                aria-label='Chat command'
                placeholder='Type "help"'
                className='terminal-input'
              />
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
};
