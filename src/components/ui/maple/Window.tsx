import { ReactNode } from 'react';

type WindowProps = {
  title: string;
  children: ReactNode;
  icon?: ReactNode;
  /** Extra content on the right side of the title bar */
  titleExtra?: ReactNode;
  id?: string;
  className?: string;
  bodyClassName?: string;
};

/** A MapleStory-style game window: framed body with a gradient title bar. */
export const Window = ({
  title,
  children,
  icon,
  titleExtra,
  id,
  className = '',
  bodyClassName = '',
}: WindowProps) => (
  <section id={id} aria-label={title} className={`mw ${className}`}>
    <header className='mw-title'>
      <span className='flex items-center gap-2'>
        {icon && <span aria-hidden='true'>{icon}</span>}
        {title}
      </span>
      {titleExtra && <span className='normal-case tracking-normal font-semibold text-xs'>{titleExtra}</span>}
    </header>
    <div className={`mw-body ${bodyClassName}`}>{children}</div>
  </section>
);
