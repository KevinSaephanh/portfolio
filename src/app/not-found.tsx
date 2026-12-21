import Link from 'next/link';
import { Window } from '@/components/ui/maple/Window';

export default function NotFound() {
  return (
    <div className='w-full max-w-md mx-auto px-3'>
      <Window title='Notice'>
        <p className='font-display font-bold text-2xl'>You can&apos;t go that way.</p>
        <p className='mt-2 text-sm text-mw-muted'>
          This map doesn&apos;t exist (404). The portal may have moved.
        </p>
        <div className='mt-5 flex justify-end'>
          <Link href='/' className='mbtn mbtn-orange'>
            Return to town
          </Link>
        </div>
      </Window>
    </div>
  );
}
