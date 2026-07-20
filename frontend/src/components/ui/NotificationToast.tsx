/**
 * NotificationToast — reads `notifications` from useAppStore and renders
 * a fixed top-right toast stack with auto-dismiss and animated enter/exit.
 */
import { useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { CheckCircle, XCircle, AlertTriangle, Info, X } from 'lucide-react';
import { useAppStore } from '@/store/useAppStore';
import type { Notification } from '@/store/useAppStore';

// ── Per-type icon map ────────────────────────────────────────────────────────
const ICONS: Record<Notification['type'], React.FC<{ className?: string }>> = {
  success: CheckCircle,
  error:   XCircle,
  warning: AlertTriangle,
  info:    Info,
};

// ── Per-type colour classes ──────────────────────────────────────────────────
const COLORS: Record<Notification['type'], string> = {
  success: 'border-green-500/30  bg-green-500/10  text-green-300',
  error:   'border-red-500/30    bg-red-500/10    text-red-300',
  warning: 'border-yellow-500/30 bg-yellow-500/10 text-yellow-300',
  info:    'border-brand-500/30  bg-brand-500/10  text-brand-300',
};

// ── Single toast item ────────────────────────────────────────────────────────
function ToastItem({ notification }: { notification: Notification }) {
  const { removeNotification } = useAppStore();
  const Icon = ICONS[notification.type];

  // Auto-dismiss after `duration` ms
  useEffect(() => {
    if (!notification.duration) return;
    const timer = setTimeout(() => {
      removeNotification(notification.id);
    }, notification.duration);
    return () => clearTimeout(timer);
  }, [notification.id, notification.duration, removeNotification]);

  return (
    <motion.div
      layout
      initial={{ opacity: 0, x: 48, scale: 0.95 }}
      animate={{ opacity: 1, x: 0,  scale: 1    }}
      exit={{    opacity: 0, x: 48, scale: 0.95 }}
      transition={{ duration: 0.2, ease: 'easeOut' }}
      className={[
        'flex items-start gap-3 p-3.5 rounded-xl border backdrop-blur-md shadow-xl',
        'min-w-[260px] max-w-[340px]',
        COLORS[notification.type],
      ].join(' ')}
    >
      <Icon className="w-4 h-4 mt-0.5 flex-shrink-0" />

      <div className="flex-1 min-w-0">
        <p className="text-sm font-semibold leading-tight">{notification.title}</p>
        {notification.message && (
          <p className="text-xs opacity-75 mt-0.5 leading-relaxed">{notification.message}</p>
        )}
      </div>

      <button
        onClick={() => removeNotification(notification.id)}
        className="flex-shrink-0 opacity-50 hover:opacity-100 transition-opacity mt-0.5"
        aria-label="Dismiss notification"
      >
        <X className="w-3.5 h-3.5" />
      </button>
    </motion.div>
  );
}

// ── Container ────────────────────────────────────────────────────────────────
export default function NotificationToast() {
  const { notifications } = useAppStore();

  return (
    <div
      className="fixed top-4 right-4 z-[9999] flex flex-col gap-2 pointer-events-none"
      aria-live="polite"
      aria-label="Notifications"
    >
      <div className="flex flex-col gap-2 pointer-events-auto">
        <AnimatePresence mode="popLayout">
          {notifications.map((n) => (
            <ToastItem key={n.id} notification={n} />
          ))}
        </AnimatePresence>
      </div>
    </div>
  );
}
