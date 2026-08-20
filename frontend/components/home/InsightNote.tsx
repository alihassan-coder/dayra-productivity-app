import React from 'react';
import { StyleSheet, View } from 'react-native';
import { spacing } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';
import { AppText } from '@/components/ui/AppText';

/**
 * Deliberately *not* a card. Everything else on this screen is a panel, so an
 * observation set on a bare accent rule breaks the rhythm and reads as a note
 * in the margin rather than another module competing for attention.
 */
export function InsightNote({ title, body }: { title: string; body: string }) {
  const { colors } = useTheme();
  return (
    <View style={[styles.note, { borderLeftColor: colors.accent }]}>
      <AppText variant="eyebrow" tone="accent">
        {title.toUpperCase()}
      </AppText>
      <AppText variant="callout" tone="muted">
        {body}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  note: {
    borderLeftWidth: 2,
    paddingLeft: spacing.lg,
    paddingVertical: spacing.xs,
    gap: spacing.sm,
  },
});
