export default function AuroraBackground() {
  return (
    <div className="fixed inset-0 pointer-events-none z-0 overflow-hidden" aria-hidden="true">
      {/* Primary aurora blob */}
      <div
        className="absolute -top-1/3 -left-1/4 w-[80vw] h-[80vh] rounded-full opacity-20"
        style={{
          background: 'radial-gradient(ellipse, #6366f1 0%, #a855f7 40%, transparent 70%)',
          filter: 'blur(80px)',
          animation: 'aurora-shift 18s ease-in-out infinite alternate',
        }}
      />
      {/* Secondary aurora blob */}
      <div
        className="absolute -bottom-1/3 -right-1/4 w-[70vw] h-[70vh] rounded-full opacity-15"
        style={{
          background: 'radial-gradient(ellipse, #ec4899 0%, #6366f1 40%, transparent 70%)',
          filter: 'blur(100px)',
          animation: 'aurora-shift 22s ease-in-out infinite alternate-reverse',
        }}
      />
      {/* Tertiary accent */}
      <div
        className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[40vw] h-[40vh] rounded-full opacity-10"
        style={{
          background: 'radial-gradient(ellipse, #3b82f6 0%, transparent 70%)',
          filter: 'blur(60px)',
          animation: 'aurora-shift 14s ease-in-out infinite',
        }}
      />
    </div>
  );
}
