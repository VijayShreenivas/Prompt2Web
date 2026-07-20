import { useEffect, useRef } from 'react';

export default function CursorGlow() {
  const glowRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const glow = glowRef.current;
    if (!glow) return;

    const move = (e: MouseEvent) => {
      glow.style.left = `${e.clientX}px`;
      glow.style.top  = `${e.clientY}px`;
      glow.style.opacity = '1';
    };

    const hide = () => { if (glow) glow.style.opacity = '0'; };

    document.addEventListener('mousemove', move, { passive: true });
    document.addEventListener('mouseleave', hide);

    return () => {
      document.removeEventListener('mousemove', move);
      document.removeEventListener('mouseleave', hide);
    };
  }, []);

  return (
    <div
      ref={glowRef}
      className="cursor-glow"
      aria-hidden="true"
      style={{ opacity: 0 }}
    />
  );
}
