import { motion } from 'framer-motion';
import type { ReactNode } from 'react';

interface GlassCardProps {
  children: ReactNode;
  className?: string;
  hover?: boolean;
  glow?: boolean;
  onClick?: () => void;
  padding?: 'sm' | 'md' | 'lg';
}

const paddings = { sm: 'p-3', md: 'p-5', lg: 'p-8' };

export default function GlassCard({
  children,
  className = '',
  hover = false,
  glow = false,
  onClick,
  padding = 'md',
}: GlassCardProps) {
  return (
    <motion.div
      onClick={onClick}
      className={[
        'glass rounded-2xl relative overflow-hidden',
        paddings[padding],
        hover && 'cursor-pointer',
        glow && 'glow-accent',
        className,
      ]
        .filter(Boolean)
        .join(' ')}
      whileHover={hover ? { scale: 1.01, borderColor: 'rgba(99,102,241,0.4)' } : undefined}
      transition={{ duration: 0.2 }}
      style={{ border: '1px solid rgba(255,255,255,0.08)' }}
    >
      {/* Subtle inner gradient */}
      <div
        className="absolute inset-0 pointer-events-none rounded-2xl"
        style={{
          background: 'linear-gradient(135deg, rgba(255,255,255,0.03) 0%, transparent 50%)',
        }}
      />
      <div className="relative z-10">{children}</div>
    </motion.div>
  );
}
