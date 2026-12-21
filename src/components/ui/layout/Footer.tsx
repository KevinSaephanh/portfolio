import { BsDiscord, BsGithub, BsLinkedin } from 'react-icons/bs';

const LINKS = [
  { href: 'https://www.linkedin.com/in/kevin-saephanh', label: 'LinkedIn', icon: BsLinkedin },
  { href: 'https://github.com/KevinSaephanh', label: 'GitHub', icon: BsGithub },
  { href: 'https://www.discord.com/users/360657658270973956', label: 'Discord', icon: BsDiscord },
];

export const Footer = () => (
  <footer className='relative flex flex-col items-center gap-2 pt-6 pb-4 px-3 text-center text-white text-outline'>
    <div className='flex gap-2'>
      {LINKS.map(({ href, label, icon: Icon }) => (
        <a
          key={label}
          href={href}
          target='_blank'
          rel='noopener noreferrer'
          aria-label={label}
          title={label}
          className='mbtn mbtn-sm mbtn-ghost !px-2.5'
        >
          <Icon size={16} aria-hidden='true' />
        </a>
      ))}
    </div>
    <p className='text-sm font-semibold'>© {new Date().getFullYear()} Kevin Saephanh</p>
  </footer>
);
