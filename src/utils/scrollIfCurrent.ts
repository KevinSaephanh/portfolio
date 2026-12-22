import { MouseEvent } from 'react';

// next/link doesn't scroll for links to the page you're already on: Quests
// again after scrolling up does nothing, and Home from /#quests only drops the
// hash. For those links, scroll to the target (or the top) ourselves.
export const scrollIfCurrent = (e: MouseEvent<HTMLAnchorElement>) => {
  const url = new URL(e.currentTarget.href);
  if (url.pathname !== location.pathname) return;
  e.preventDefault();
  if (url.hash !== location.hash) history.pushState(null, '', url.pathname + url.hash);
  if (url.hash) document.getElementById(url.hash.slice(1))?.scrollIntoView();
  else window.scrollTo({ top: 0 });
};
