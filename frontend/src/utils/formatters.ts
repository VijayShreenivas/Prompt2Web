/** Utility formatting functions. */

/** Format bytes to human-readable string. */
export function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`;
}

/** Format a date string into a friendly relative time. */
export function formatRelativeTime(dateStr: string): string {
  const date = new Date(dateStr);
  const now = new Date();
  const diff = Math.floor((now.getTime() - date.getTime()) / 1000);

  if (diff < 60)  return 'just now';
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return date.toLocaleDateString();
}

/** Format milliseconds to a friendly string. */
export function formatDuration(ms: number): string {
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

/** Truncate a string with ellipsis. */
export function truncate(str: string, maxLen = 60): string {
  return str.length > maxLen ? `${str.slice(0, maxLen)}…` : str;
}

/** Map file extension to a color class for the file explorer. */
export function getFileColor(path: string): string {
  if (path.endsWith('.html')) return 'text-orange-400';
  if (path.endsWith('.css'))  return 'text-blue-400';
  if (path.endsWith('.js'))   return 'text-yellow-400';
  if (path.endsWith('.ts') || path.endsWith('.tsx')) return 'text-cyan-400';
  if (path.endsWith('.json')) return 'text-green-400';
  if (path.endsWith('.md'))   return 'text-purple-400';
  return 'text-slate-400';
}

/** Get a language-specific icon emoji. */
export function getFileIcon(path: string): string {
  if (path.endsWith('.html')) return '🌐';
  if (path.endsWith('.css'))  return '🎨';
  if (path.endsWith('.js') || path.endsWith('.ts') || path.endsWith('.tsx') || path.endsWith('.jsx')) return '⚡';
  if (path.endsWith('.json')) return '📋';
  if (path.endsWith('.md'))   return '📝';
  return '📄';
}
