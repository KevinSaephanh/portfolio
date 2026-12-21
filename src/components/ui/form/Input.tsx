import { forwardRef, InputHTMLAttributes } from 'react';

type InputProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  name: string;
};

export const Input = forwardRef<HTMLInputElement, InputProps>(({ name, label, ...props }, ref) => (
  <div className='w-full'>
    <label htmlFor={name} className='mw-label block mb-1'>
      {label}
    </label>
    <input ref={ref} id={name} name={name} className='mw-input' {...props} />
  </div>
));

Input.displayName = 'Input';
