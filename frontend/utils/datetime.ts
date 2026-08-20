/** Formatting helpers shared by every screen that shows a date. */

const time = new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' });
const dayAndTime = new Intl.DateTimeFormat(undefined, {
  month: 'short',
  day: 'numeric',
  hour: 'numeric',
  minute: '2-digit',
});
const fullDate = new Intl.DateTimeFormat(undefined, { weekday: 'long', month: 'long', day: 'numeric' });

const DAY_MS = 24 * 60 * 60 * 1000;

const startOfDay = (value: Date) => new Date(value.getFullYear(), value.getMonth(), value.getDate());

/** Whole days from today: 0 today, -1 yesterday, 1 tomorrow. */
function dayOffset(value: Date, now: Date): number {
  return Math.round((startOfDay(value).getTime() - startOfDay(now).getTime()) / DAY_MS);
}

export interface DueLabel {
  text: string;
  overdue: boolean;
}

/**
 * A due date phrased the way a person would say it. Times today read as a bare
 * clock time; nearby days get a name; anything further falls back to a date.
 */
export function formatDue(value: string, now: Date = new Date()): DueLabel {
  const due = new Date(value);
  if (Number.isNaN(due.getTime())) return { text: '', overdue: false };

  const overdue = due.getTime() < now.getTime();
  const offset = dayOffset(due, now);

  if (offset === 0) return { text: time.format(due), overdue };
  if (offset === -1) return { text: `Yesterday, ${time.format(due)}`, overdue };
  if (offset === 1) return { text: `Tomorrow, ${time.format(due)}`, overdue };
  return { text: dayAndTime.format(due), overdue };
}

export const formatToday = (now: Date = new Date()): string => fullDate.format(now);

export function greetingFor(now: Date = new Date()): string {
  const hour = now.getHours();
  if (hour < 12) return 'Good morning';
  if (hour < 18) return 'Good afternoon';
  return 'Good evening';
}

/** Minutes rendered compactly: 45 min, 1h, 1h 30m. */
export function formatDuration(minutes: number): string {
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return rest ? `${hours}h ${rest}m` : `${hours}h`;
}
