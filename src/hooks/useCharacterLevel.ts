'use client';

import { useEffect, useState } from 'react';

// One level per full year since the career started (Jan 2020).
// EXP is how far through the current year we are.
const CAREER_START = Date.UTC(2020, 0, 1);
const YEAR_MS = 365.2425 * 24 * 60 * 60 * 1000;

export const getCharacterLevel = (now = Date.now()) => {
  const years = (now - CAREER_START) / YEAR_MS;
  const level = Math.floor(years);
  return { level, exp: (years - level) * 100 };
};

/**
 * Computed after mount so the prerendered HTML never disagrees with the visitor's clock.
 * Before mount: a fixed fallback level and no EXP value.
 */
export const useCharacterLevel = () => {
  const [state, setState] = useState<{ level: number; exp: number | null }>({
    level: 6,
    exp: null,
  });
  useEffect(() => setState(getCharacterLevel()), []);
  return state;
};
