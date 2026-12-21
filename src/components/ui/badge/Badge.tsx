import { FC } from 'react';

type BadgeProps = {
  text: string;
  colorStyles?: string;
};

export const Badge: FC<BadgeProps> = ({ text, colorStyles }) => (
  <li
    className={`rounded-full px-2.5 py-0.5 mb-2 mr-2 ${colorStyles}`}
  >
    {text}
  </li>
);
