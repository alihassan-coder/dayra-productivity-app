import { useCallback, useMemo } from 'react';
import { api, jsonBody } from '@/services/api';
import { useApiResource } from '@/hooks/useApiResource';
import { toggleTaskCompletion } from '@/utils/tasks';
import type { Commitment, Insight, Task } from '@/types/models';

export interface TodayData {
  tasks: Task[];
  commitments: Commitment[];
  insight?: Insight;
  completed_count: number;
  total_count: number;
}

const isOpen = (task: Task) => task.status !== 'completed' && task.status !== 'cancelled';

const isOverdue = (task: Task, now: number) =>
  Boolean(task.due_at) && new Date(task.due_at as string).getTime() < now && isOpen(task);

/**
 * Owns the home screen's data: fetching, the overdue/today split, and
 * optimistic completion. Keeping it out of the component leaves the screen as
 * a description of the layout.
 */
export function useToday() {
  const resource = useApiResource<TodayData>('/api/productivity/today');
  const { data, setData } = resource;

  const groups = useMemo(() => {
    const tasks = data?.tasks ?? [];
    const now = Date.now();
    const overdue = tasks.filter((task) => isOverdue(task, now));
    const overdueIds = new Set(overdue.map((task) => task.id));
    return {
      overdue,
      today: tasks.filter((task) => !overdueIds.has(task.id)),
      focus: overdue[0] ?? tasks.find((task) => task.status === 'in_progress') ?? tasks[0],
    };
  }, [data?.tasks]);

  /**
   * Flips the row immediately and reconciles with the server afterwards. On
   * failure the previous list is restored so the UI never claims a completion
   * the backend rejected.
   */
  const completeTask = useCallback(
    async (task: Task) => {
      const previous = data;
      if (!previous) return;

      const wasCompleted = task.status === 'completed';
      setData({
        ...previous,
        tasks: toggleTaskCompletion(previous.tasks, task.id),
        completed_count: Math.max(0, previous.completed_count + (wasCompleted ? -1 : 1)),
      });

      try {
        if (wasCompleted) {
          await api(`/api/tasks/${task.id}`, { method: 'PATCH', body: jsonBody({ status: 'pending' }) });
        } else {
          await api(`/api/tasks/${task.id}/complete`, { method: 'POST' });
        }
      } catch {
        setData(previous);
      }
    },
    [data, setData],
  );

  return { ...resource, ...groups, completeTask };
}
