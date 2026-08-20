import React from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { radius, spacing, touchTarget } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';
import { AppText } from '@/components/ui/AppText';
import { Surface } from '@/components/ui/Surface';
import { formatDuration, formatDue } from '@/utils/datetime';
import type { Task } from '@/types/models';

interface FocusCardProps {
  task?: Task;
  onTalk: () => void;
  onOpenTask: (task: Task) => void;
}

/**
 * The emotional centre of the home screen: one thing to do, and one way to
 * talk about it. It is the only element on the highest surface rung, which is
 * what makes it read as the primary object without shouting in colour.
 */
export function FocusCard({ task, onTalk, onOpenTask }: FocusCardProps) {
  const { colors } = useTheme();
  const due = task?.due_at ? formatDue(task.due_at) : null;

  return (
    <Surface level="high" elevated style={styles.card}>
      <Pressable
        accessibilityRole={task ? 'button' : undefined}
        accessibilityLabel={task ? `Open ${task.title}` : undefined}
        disabled={!task}
        onPress={() => task && onOpenTask(task)}
        style={styles.body}
      >
        <AppText variant="eyebrow" tone="accent">
          TODAY’S FOCUS
        </AppText>

        <AppText variant="titleSerif" numberOfLines={3}>
          {task?.title ?? 'Choose one meaningful thing'}
        </AppText>

        {task ? (
          (due || task.estimated_minutes) && (
            <View style={styles.meta}>
              {due && (
                <AppText variant="caption" tone={due.overdue ? 'danger' : 'muted'}>
                  {due.overdue ? `Overdue · ${due.text}` : due.text}
                </AppText>
              )}
              {task.estimated_minutes ? (
                <AppText variant="caption" tone="muted">
                  {formatDuration(task.estimated_minutes)}
                </AppText>
              ) : null}
            </View>
          )
        ) : (
          <AppText variant="callout" tone="muted">
            Nothing is picked yet. Say what’s on your mind and Dayra will help you choose.
          </AppText>
        )}
      </Pressable>

      <View style={[styles.divider, { backgroundColor: colors.line }]} />

      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Talk to Dayra"
        onPress={onTalk}
        style={({ pressed }) => [styles.talk, pressed && { opacity: 0.75 }]}
      >
        <View style={[styles.mic, { backgroundColor: colors.accent }]}>
          <Ionicons name="mic" size={18} color={colors.onAccent} />
        </View>
        <View style={styles.talkCopy}>
          <AppText variant="label">Talk it through</AppText>
          <AppText variant="caption" tone="subtle">
            Speak naturally — Dayra turns it into a plan
          </AppText>
        </View>
        <Ionicons name="chevron-forward" size={16} color={colors.inkSubtle} />
      </Pressable>
    </Surface>
  );
}

const styles = StyleSheet.create({
  card: { padding: 0, gap: 0, borderRadius: radius.xl },
  body: { padding: spacing.xl, gap: spacing.md },
  meta: { flexDirection: 'row', gap: spacing.md, flexWrap: 'wrap' },
  divider: { height: StyleSheet.hairlineWidth },
  talk: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    minHeight: touchTarget + 14,
    paddingHorizontal: spacing.xl,
    paddingVertical: spacing.md,
  },
  mic: {
    width: 36,
    height: 36,
    borderRadius: radius.pill,
    alignItems: 'center',
    justifyContent: 'center',
  },
  talkCopy: { flex: 1, gap: 2 },
});
