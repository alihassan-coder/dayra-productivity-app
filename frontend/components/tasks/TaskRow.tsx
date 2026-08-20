import React from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { router } from 'expo-router';
import { radius, spacing, touchTarget } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';
import { AppText } from '@/components/ui/AppText';
import { formatDuration, formatDue } from '@/utils/datetime';
import type { Task } from '@/types/models';

interface TaskRowProps {
  task: Task;
  onComplete?: (task: Task) => void;
  /** Suppresses the divider on the final row of a group. */
  isLast?: boolean;
}

export function TaskRow({ task, onComplete, isLast = false }: TaskRowProps) {
  const { colors } = useTheme();
  const completed = task.status === 'completed';
  const due = task.due_at ? formatDue(task.due_at) : null;
  const urgent = task.priority === 'high' || task.priority === 'urgent';

  const toggle = () => {
    void Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    onComplete?.(task);
  };

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`Open ${task.title}`}
      onPress={() => router.push(`/tasks/${task.id}`)}
      style={({ pressed }) => [
        styles.row,
        !isLast && { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: colors.line },
        pressed && { backgroundColor: colors.surfaceHigh },
      ]}
    >
      <Pressable
        accessibilityRole="checkbox"
        accessibilityState={{ checked: completed }}
        accessibilityLabel={completed ? `Mark ${task.title} as not done` : `Complete ${task.title}`}
        hitSlop={12}
        onPress={toggle}
        style={[
          styles.checkbox,
          {
            borderColor: completed ? colors.accent : colors.controlBorder,
            backgroundColor: completed ? colors.accent : 'transparent',
          },
        ]}
      >
        {completed && <Ionicons name="checkmark" size={14} color={colors.onAccent} />}
      </Pressable>

      <View style={styles.copy}>
        <View style={styles.titleRow}>
          {urgent && !completed && <View style={[styles.priorityDot, { backgroundColor: colors.accent }]} />}
          <AppText
            numberOfLines={2}
            tone={completed ? 'subtle' : 'default'}
            style={[styles.title, completed && styles.struck]}
          >
            {task.title}
          </AppText>
        </View>

        {(due || task.estimated_minutes || task.status === 'blocked') && (
          <View style={styles.meta}>
            {due && (
              <AppText variant="caption" tone={due.overdue && !completed ? 'danger' : 'subtle'}>
                {due.overdue && !completed ? `Overdue · ${due.text}` : due.text}
              </AppText>
            )}
            {task.estimated_minutes ? (
              <AppText variant="caption" tone="subtle">
                {formatDuration(task.estimated_minutes)}
              </AppText>
            ) : null}
            {task.status === 'blocked' && (
              <AppText variant="caption" tone="danger">
                Blocked
              </AppText>
            )}
          </View>
        )}
      </View>

      <Ionicons name="chevron-forward" size={16} color={colors.inkSubtle} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    minHeight: touchTarget + 20,
    paddingVertical: spacing.md,
    paddingHorizontal: spacing.lg,
  },
  checkbox: {
    width: 22,
    height: 22,
    borderRadius: radius.pill,
    borderWidth: 1.5,
    alignItems: 'center',
    justifyContent: 'center',
  },
  copy: { flex: 1, gap: spacing.xs },
  titleRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  title: { flex: 1 },
  struck: { textDecorationLine: 'line-through' },
  priorityDot: { width: 6, height: 6, borderRadius: radius.pill },
  meta: { flexDirection: 'row', gap: spacing.md, flexWrap: 'wrap' },
});
