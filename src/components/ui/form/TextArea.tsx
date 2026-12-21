import { forwardRef, TextareaHTMLAttributes, useState } from 'react';

type TextAreaProps = TextareaHTMLAttributes<HTMLTextAreaElement> & {
  label: string;
  name: string;
};

export const TextArea = forwardRef<HTMLTextAreaElement, TextAreaProps>(
  ({ name, label, maxLength, onChange, ...props }, ref) => {
    const [count, setCount] = useState(0);

    return (
      <div className='w-full'>
        <label htmlFor={name} className='mw-label block mb-1'>
          {label}
        </label>
        <textarea
          ref={ref}
          id={name}
          name={name}
          maxLength={maxLength}
          rows={4}
          className='mw-input resize-y'
          onChange={e => {
            setCount(e.target.value.replace(/\r/g, '').length);
            onChange?.(e);
          }}
          {...props}
        />
        {maxLength && (
          <p
            className={`text-xs text-right tabular-nums ${
              count >= maxLength ? 'error-text' : 'text-mw-muted'
            }`}
          >
            {count} / {maxLength}
          </p>
        )}
      </div>
    );
  }
);

TextArea.displayName = 'TextArea';
