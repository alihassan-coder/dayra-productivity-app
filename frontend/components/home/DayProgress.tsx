import React, { useEffect, useRef } from 'react';
import { Animated, StyleSheet, View } from 'react-native';
import { motion, radius, spacing } from '@/constants/theme';
import { useReducedMotion } from '@/hooks/useReducedMotion';
import { useTheme } from '@/providers/ThemeProvider';
import { AppText } from '@/components/ui/AppText';

interface DayProgressProps {
  completed: number;
  total: number;
}

/**
 * The day's progress, stated plainly. The old build buried this in a caption;
 * given a tabular figure and a rule of its own it becomes the one number worth
 * glancing at.
 */
export function DayProgress({ completed, total }: DayProgressProps) {
  const { colors } = useTheme();
  const reduceMotion = useReducedMotion();
  const ratio = total > 0 ? Math.min(1, Math.max(0, completed / total)) : 0;
  const fill = useRef(new Animated.Value(reduceMotion ? ratio : 0)).current;

  useEffect(() => {
    if (reduceMotion) {
      fill.setValue(ratio);
      return;
    }
    const animation = Animated.timing(fill, {
      toValue: ratio,
      duration: motion.slow,
      useNativeDriver: false,
    });
    animation.start();
    return () => animation.stop();
  }, [fill, ratio, reduceMotion]);

  const width = fill.interpolate({ inputRange: [0, 1], outputRange: ['0%', '100%'] });
  const summary = `${completed} of ${total} done today`;

  return (
    <View
      style={styles.wrapper}
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel={summary}
      accessibilityValue={{ min: 0, max: total, now: completed }}
    >
      <View style={styles.labels}>
        <View style={styles.count}>
          <AppText variant="numeric">{completed}</AppText>
          <AppText variant="caption" tone="subtle">
            {' '}
            / {total} done
          </AppText>
        </View>
        <AppText variant="caption" tone="subtle">
          {total - completed === 0 ? 'All clear' : `${total - completed} to go`}
        </AppText>
      </View>

      <View style={[styles.track, { backgroundColor: colors.accentSoft }]}>
        <Animated.View style={[styles.fill, { width, backgroundColor: colors.accent }]} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { gap: spacing.sm },
  labels: { flexDirection: 'row', alignItems: 'baseline', justifyContent: 'space-between' },
  count: { flexDirection: 'row', alignItems: 'baseline' },
  track: { height: 4, borderRadius: radius.pill, overflow: 'hidden' },
  fill: { height: '100%', borderRadius: radius.pill },
});
