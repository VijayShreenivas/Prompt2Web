import { motion } from 'framer-motion';

interface GlowRingProps {
  size?: number;
  color?: string;
  duration?: number;
  delay?: number;
  opacity?: number;
  className?: string;
}

export default function GlowRing({
  size = 400,
  color = '#6366f1',
  duration = 10,
  delay = 0,
  opacity = 0.12,
  className = '',
}: GlowRingProps) {
  return (
    <motion.div
      className={`pointer-events-none absolute rounded-full ${className}`}
      style={{
        width: size,
        height: size,
        border: `1px solid ${color}`,
        boxShadow: `0 0 30px ${color}40, inset 0 0 30px ${color}20`,
        opacity,
      }}
      animate={{ rotate: 360, scale: [1, 1.04, 1] }}
      transition={{
        rotate: { duration, ease: 'linear', repeat: Infinity, delay },
        scale:  { duration: duration / 2, ease: 'easeInOut', repeat: Infinity, repeatType: 'reverse', delay },
      }}
    />
  );
}
