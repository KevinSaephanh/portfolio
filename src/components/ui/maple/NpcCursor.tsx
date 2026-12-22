import Image from 'next/image';

/** The bobbing pixel hand shown beside the hovered or focused menu option. */
export const NpcCursor = () => (
  <Image
    src='/assets/cursor.webp'
    alt=''
    aria-hidden='true'
    width={22}
    height={19}
    className='npc-cursor'
  />
);
