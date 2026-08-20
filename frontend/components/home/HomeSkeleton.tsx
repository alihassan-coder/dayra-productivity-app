import React from 'react';
import { StyleSheet, View } from 'react-native';
import { radius, spacing } from '@/constants/theme';
import { Skeleton } from '@/components/ui/States';
import { Surface } from '@/components/ui/Surface';

/**
 * Mirrors the real layout so the page does not reflow when data lands. The
 * focus card, the progress rule, and three task rows all hold their space.
 */
export function HomeSkeleton() {
  return (
    <View style={styles.wrapper} accessibilityLabel="Loading your day" accessibilityRole="progressbar">
      <Surface level="high" style={styles.focus}>
        <Skeleton height={11} width="34%" />
        <Skeleton height={26} width="82%" />
        <Skeleton height={12} width="46%" />
      </Surface>

      <View style={styles.progress}>
        <Skeleton height={14} width="38%" />
        <Skeleton height={4} style={styles.track} />
      </View>

      <Surface level="flat" padded={false}>
        {[0, 1, 2].map((row) => (
          <View key={row} style={styles.row}>
            <Skeleton height={22} width={22} style={styles.checkbox} />
            <View style={styles.rowCopy}>
              <Skeleton height={14} width={`${78 - row * 12}%`} />
              <Skeleton height={10} width="30%" />
            </View>
          </View>
        ))}
      </Surface>
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: { gap: spacing.xl },
  focus: { borderRadius: radius.xl, padding: spacing.xl, gap: spacing.md },
  progress: { gap: spacing.sm },
  track: { borderRadius: radius.pill },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.lg,
  },
  checkbox: { borderRadius: radius.pill },
  rowCopy: { flex: 1, gap: spacing.sm },
});
