'use client';

import Image from 'next/image';
import { useRef, useState, ChangeEvent, FormEvent } from 'react';
import { BsDiscord, BsGithub, BsLinkedin } from 'react-icons/bs';
import { PiEnvelopeSimpleFill } from 'react-icons/pi';
import { Input } from '@/components/ui/form/Input';
import { TextArea } from '@/components/ui/form/TextArea';
import { Window } from '@/components/ui/maple/Window';
import { useUI } from '@/context/UIContext';

const EMPTY = { name: '', email: '', message: '' };

const SOCIALS = [
  { href: 'https://www.linkedin.com/in/kevin-saephanh', label: 'LinkedIn', icon: BsLinkedin },
  { href: 'https://github.com/KevinSaephanh', label: 'GitHub', icon: BsGithub },
  { href: 'https://www.discord.com/users/360657658270973956', label: 'Discord', icon: BsDiscord },
];

export default function Page() {
  const { contentVisible } = useUI();
  const inputs = useRef<{ [key: string]: string }>({ ...EMPTY });
  const [submitDisabled, setSubmitDisabled] = useState(true);
  const [sending, setSending] = useState(false);
  const [submitMessage, setSubmitMessage] = useState('');
  const [submitSuccess, setSubmitSuccess] = useState(false);
  // Bumped after a send to remount a blank form. form.reset() would clear the
  // fields behind React's back, so retyping or autofilling the same text
  // wouldn't fire onChange and Send would stay disabled.
  const [formKey, setFormKey] = useState(0);

  const handleInput = (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name: key, value } = e.target;
    inputs.current[key] = value;
    const { name, email, message } = inputs.current;
    setSubmitDisabled(!name || !email || !message);
  };

  const handleSubmit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setSending(true);

    try {
      const res = await fetch('/api/contact', {
        method: 'POST',
        headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
        body: JSON.stringify(inputs.current),
      });
      const { status, message } = await res.json();
      const ok = status === 200;
      if (ok) {
        setFormKey(k => k + 1);
        inputs.current = { ...EMPTY };
        setSubmitDisabled(true);
      }
      setSubmitSuccess(ok);
      setSubmitMessage(message);
    } catch {
      setSubmitSuccess(false);
      setSubmitMessage('Email failed to send');
    } finally {
      setSending(false);
      setTimeout(() => setSubmitMessage(''), 5000);
    }
  };

  return (
    <div
      aria-hidden={!contentVisible}
      className={`w-full max-w-2xl mx-auto px-3 transition-opacity duration-500 ${
        contentVisible ? 'opacity-100' : 'opacity-0 pointer-events-none'
      }`}
    >
      <Window title='Send a Note' icon={<PiEnvelopeSimpleFill />}>
        <div className='flex items-start gap-4'>
          <div className='flex flex-col items-center gap-1.5 shrink-0'>
            <div className='portrait w-[76px] h-[76px]'>
              <Image
                src='/assets/me.webp'
                alt=''
                width={76}
                height={76}
                className='w-full h-full object-cover'
              />
            </div>
            <span className='nametag'>Kevin</span>
          </div>
          <div className='min-w-0'>
            <h1 className='font-display font-bold text-3xl leading-tight'>Contact</h1>
            <p className='mt-1 text-sm md:text-base text-mw-muted'>
              Leave a note and I&apos;ll get back to you.
            </p>
            <div className='mt-3 flex flex-wrap gap-2'>
              {SOCIALS.map(({ href, label, icon: Icon }) => (
                <a
                  key={label}
                  href={href}
                  target='_blank'
                  rel='noopener noreferrer'
                  className='mbtn mbtn-sm'
                >
                  <Icon size={14} aria-hidden='true' />
                  {label}
                </a>
              ))}
            </div>
          </div>
        </div>

        <form key={formKey} className='mw-panel mt-5 p-4 md:p-5 flex flex-col gap-4' onSubmit={handleSubmit}>
          <Input
            type='text'
            name='name'
            label='Name'
            placeholder='Your name'
            minLength={3}
            maxLength={100}
            onChange={handleInput}
            required
          />
          <Input
            type='email'
            name='email'
            label='Email'
            placeholder='you@example.com'
            minLength={7}
            maxLength={100}
            onChange={handleInput}
            required
          />
          <TextArea
            name='message'
            label='Message'
            placeholder='Questions, comments, concerns?'
            minLength={5}
            maxLength={300}
            onChange={handleInput}
            required
          />
          {/* Spam trap: out of sight for people, but bots tend to fill in every field */}
          <div className='absolute -left-[9999px]' aria-hidden='true'>
            <input type='text' name='topic' tabIndex={-1} autoComplete='off' onChange={handleInput} />
          </div>
          <div className='flex items-center justify-between gap-3'>
            <p role='status' className={`text-sm font-semibold ${submitSuccess ? 'success-text' : 'error-text'}`}>
              {submitMessage}
            </p>
            <button type='submit' className='mbtn mbtn-orange' disabled={submitDisabled || sending}>
              {sending ? 'Sending…' : 'Send'}
            </button>
          </div>
        </form>
      </Window>
    </div>
  );
}
