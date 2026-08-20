import React from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { spacing } from '@/constants/theme';
import { useAuth } from '@/providers/AuthProvider';
import { useToday } from '@/hooks/useToday';
import { formatToday, greetingFor } from '@/utils/datetime';
import { AppText } from '@/components/ui/AppText';
import { Screen } from '@/components/ui/Screen';
import { ProfileAvatar } from '@/components/ui/ProfileAvatar';
import { EmptyState, ErrorState } from '@/components/ui/States';
import { DayProgress } from '@/components/home/DayProgress';
import { FocusCard } from '@/components/home/FocusCard';
import { HomeSkeleton } from '@/components/home/HomeSkeleton';
import { InsightNote } from '@/components/home/InsightNote';
import { NavigationGroup, type NavigationLink } from '@/components/home/NavigationGroup';
import { QuickActions, type QuickAction } from '@/components/home/QuickActions';
import { TaskGroup } from '@/components/home/TaskGroup';

const QUICK_ACTIONS: QuickAction[] = [
  { label: 'Add task', icon: 'add', onPress: () => router.push('/tasks/new') },
  { label: 'I’m stuck', icon: 'help-buoy-outline', onPress: () => router.push('/stuck') },
  { label: 'Review day', icon: 'moon-outline', onPress: () => router.push('/reviews/daily') },
];

const NAVIGATION_LINKS: NavigationLink[] = [
  {
    label: 'Projects',
    caption: 'Related work, kept together',
    icon: 'folder-open-outline',
    onPress: () => router.push('/projects'),
  },
  {
    label: 'Activity history',
    caption: 'What changed, and when',
    icon: 'time-outline',
    onPress: () => router.push('/history'),
  },
  {
    label: 'What Dayra remembers',
    caption: 'Context saved about you',
    icon: 'book-outline',
    onPress: () => router.push('/memories'),
  },
];

export default function Home() {
  const { user } = useAuth();
  const today = useToday();

  const firstName = user?.name?.split(' ')[0] ?? 'there';
  const showSkeleton = today.loading && !today.data;
  const hasTasks = today.overdue.length + today.today.length > 0;

  const header = (
    <View style={styles.header}>
      <View style={styles.headerCopy}>
        <AppText variant="eyebrow" tone="subtle">
          {formatToday().toUpperCase()}
        </AppText>
        <AppText variant="displaySerif">
          {greetingFor()}, {firstName}
        </AppText>
      </View>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Open settings"
        hitSlop={8}
        onPress={() => router.push('/settings')}
      >
        <ProfileAvatar name={user?.name ?? 'Dayra user'} />
      </Pressable>
    </View>
  );

  return (
    <Screen header={header} refreshing={today.loading} onRefresh={today.reload}>
      {showSkeleton ? (
        <HomeSkeleton />
      ) : today.error ? (
        <ErrorState message={today.error} onRetry={today.reload} />
      ) : (
        <>
          <FocusCard
            task={today.focus}
            onTalk={() => router.push('/voice')}
            onOpenTask={(task) => router.push(`/tasks/${task.id}`)}
          />

          {Boolean(today.data?.total_count) && (
            <DayProgress
              completed={today.data?.completed_count ?? 0}
              total={today.data?.total_count ?? 0}
            />
          )}

          <QuickActions actions={QUICK_ACTIONS} />

          {hasTasks ? (
            <View style={styles.lists}>
              <TaskGroup
                title="Overdue"
                tasks={today.overdue}
                onComplete={today.completeTask}
                urgent
              />
              <TaskGroup title="On your plate" tasks={today.today} onComplete={today.completeTask} />
            </View>
          ) : (
            <EmptyState
              icon="sunny-outline"
              title="Nothing is waiting for you"
              body="Tell Dayra what you’d like to accomplish, or add a task yourself."
              actionLabel="Capture a task"
              onAction={() => router.push('/tasks/new')}
            />
          )}

          {today.data?.insight && (
            <InsightNote title="A useful thought" body={today.data.insight.body} />
          )}

          <NavigationGroup links={NAVIGATION_LINKS} />
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  header: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    gap: spacing.lg,
  },
  headerCopy: { flex: 1, gap: spacing.sm },
  lists: { gap: spacing.xl },
});
