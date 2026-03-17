import React, { useState, useRef, useEffect } from 'react';
import { createPortal } from 'react-dom';
import clsx from 'clsx';
import { useTheme } from '../contexts/ThemeContext';

interface TooltipProps {
  content: React.ReactNode;
  children: React.ReactElement;
  delay?: number;
  position?: 'top' | 'bottom' | 'left' | 'right';
  className?: string;
  disabled?: boolean;
}

export const Tooltip: React.FC<TooltipProps> = ({
  content,
  children,
  delay = 500,
  position = 'top',
  className,
  disabled = false
}) => {
  const [isVisible, setIsVisible] = useState(false);
  const [coords, setCoords] = useState({ x: 0, y: 0 });
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);
  const targetRef = useRef<HTMLElement | null>(null);
  const tooltipRef = useRef<HTMLDivElement | null>(null);
  const { isDark } = useTheme();

  useEffect(() => {
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  const showTooltip = () => {
    if (disabled || !targetRef.current) return;

    timeoutRef.current = setTimeout(() => {
      const rect = targetRef.current?.getBoundingClientRect();
      if (!rect) return;

      let x = rect.left + rect.width / 2;
      let y = rect.top;

      switch (position) {
        case 'bottom':
          y = rect.bottom;
          break;
        case 'left':
          x = rect.left;
          y = rect.top + rect.height / 2;
          break;
        case 'right':
          x = rect.right;
          y = rect.top + rect.height / 2;
          break;
      }

      setCoords({ x, y });
      setIsVisible(true);
    }, delay);
  };

  const hideTooltip = () => {
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }
    setIsVisible(false);
  };

  const tooltipElement = isVisible && (
    <div
      ref={tooltipRef}
      className={clsx(
        'fixed z-50 px-3 py-2 text-sm rounded-lg shadow-lg pointer-events-none',
        'animate-fade-in transform',
        isDark ? 'bg-gray-800 text-gray-200' : 'bg-gray-900 text-white',
        position === 'top' && '-translate-x-1/2 -translate-y-full -mt-2',
        position === 'bottom' && '-translate-x-1/2 translate-y-2',
        position === 'left' && '-translate-x-full -translate-y-1/2 -ml-2',
        position === 'right' && 'translate-x-2 -translate-y-1/2',
        className
      )}
      style={{
        left: `${coords.x}px`,
        top: `${coords.y}px`,
      }}
    >
      {content}
      <div
        className={clsx(
          'absolute w-0 h-0 border-4 border-transparent',
          position === 'top' && 'bottom-0 left-1/2 -translate-x-1/2 translate-y-full border-t-gray-900 dark:border-t-gray-800',
          position === 'bottom' && 'top-0 left-1/2 -translate-x-1/2 -translate-y-full border-b-gray-900 dark:border-b-gray-800',
          position === 'left' && 'right-0 top-1/2 -translate-y-1/2 translate-x-full border-l-gray-900 dark:border-l-gray-800',
          position === 'right' && 'left-0 top-1/2 -translate-y-1/2 -translate-x-full border-r-gray-900 dark:border-r-gray-800'
        )}
      />
    </div>
  );

  return (
    <>
      {React.cloneElement(children, {
        ref: (el: HTMLElement) => {
          targetRef.current = el;
          // Preserve any existing ref
          const { ref } = children as any;
          if (ref) {
            if (typeof ref === 'function') {
              ref(el);
            } else if (ref.current !== undefined) {
              ref.current = el;
            }
          }
        },
        onMouseEnter: (e: React.MouseEvent) => {
          showTooltip();
          children.props.onMouseEnter?.(e);
        },
        onMouseLeave: (e: React.MouseEvent) => {
          hideTooltip();
          children.props.onMouseLeave?.(e);
        },
        onFocus: (e: React.FocusEvent) => {
          showTooltip();
          children.props.onFocus?.(e);
        },
        onBlur: (e: React.FocusEvent) => {
          hideTooltip();
          children.props.onBlur?.(e);
        },
      })}
      {createPortal(tooltipElement, document.body)}
    </>
  );
};

// Rich tooltip component for detailed information
interface RichTooltipProps {
  title: string;
  description?: string;
  details?: Array<{ label: string; value: string }>;
  children: React.ReactElement;
  delay?: number;
  position?: 'top' | 'bottom' | 'left' | 'right';
  className?: string;
  disabled?: boolean;
}

export const RichTooltip: React.FC<RichTooltipProps> = ({
  title,
  description,
  details,
  children,
  ...props
}) => {
  const content = (
    <div className="max-w-xs space-y-2">
      <div className="font-semibold">{title}</div>
      {description && (
        <div className="text-xs opacity-90">{description}</div>
      )}
      {details && details.length > 0 && (
        <div className="space-y-1 pt-2 border-t border-gray-700 dark:border-gray-600">
          {details.map((detail, index) => (
            <div key={index} className="flex justify-between text-xs">
              <span className="opacity-75">{detail.label}:</span>
              <span className="font-medium ml-2">{detail.value}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );

  return <Tooltip content={content} {...props}>{children}</Tooltip>;
};