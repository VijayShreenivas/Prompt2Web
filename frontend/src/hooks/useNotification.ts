import { useCallback } from 'react';
import { useAppStore } from '@/store/useAppStore';

export function useNotification() {
  const { addNotification, removeNotification } = useAppStore();

  const notify = useCallback(
    (
      type: 'success' | 'error' | 'info' | 'warning',
      title: string,
      message?: string,
      duration = 4000,
    ) => {
      addNotification({ type, title, message, duration });
    },
    [addNotification],
  );

  return { notify, removeNotification };
}
