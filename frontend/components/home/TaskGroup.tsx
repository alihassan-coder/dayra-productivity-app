import React from 'react';
import { StyleSheet, View } from 'react-native';
import { spacing } from '@/constants/theme';
import { AppText } from '@/components/ui/AppText';
import { Surface } from '@/components/ui/Surface';
import { TaskRow } from '@/components/tasks/TaskRow';
import type { Task } from '@/types/models';

interface TaskGroupProps {
  title: string;
  tasks: Task[];
  onComplete: (task: Task) => void;
  /** Marks the group as needing attention (used for overdue work). */
  urgent?: boolean;
  trailing?: React.ReactNode;
}

/**
 * A labelled group of tasks on one panel. Splitting overdue work from today's
 * work is the whole point: a single flat list hides the fact that something
 * has already slipped.
 */
export function TaskGroup({ title, tasks, onComplete, urgent = false, trailing }: TaskGroupProps) {
  if (tasks.length === 0) return null;

  return (
    <View style={styles.group}>
      <View style={styles.header}>
        <AppText variant="eyebrow" tone={urgent ? 'danger' : 'subtle'}>
          {title.toUpperCase()}
        </AppText>
        {trailing}
      </View>
      <Surface level="flat" padded={false}>
        {tasks.map((task, index) => (
          <TaskRow
            key={task.id}
            task={task}
            onComplete={onComplete}
            isLast={index === tasks.length - 1}
          />
        ))}
      </Surface>
    </View>
  );
}

const styles = StyleSheet.create({
  group: { gap: spacing.md },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: spacing.xs,
  },
});
