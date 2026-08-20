import React from 'react';
import { Pressable, ScrollView, StyleSheet } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { gutter, radius, spacing, touchTarget } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';
import { AppText } from '@/components/ui/AppText';

export interface QuickAction {
  label: string;
  icon: keyof typeof Ionicons.glyphMap;
  onPress: () => void;
}

/**
 * Text-led chips rather than a row of icon circles. Icon-circle triplets are
 * the most over-used shape in app design and they force every action to look
 * equally important; a label-first chip stays legible and honest.
 *
 * The row scrolls horizontally so long labels are never truncated at small
 * text sizes, and it bleeds to the screen edge so the row reads as continuous.
 */
export function QuickActions({ actions }: { actions: QuickAction[] }) {
  const { colors } = useTheme();
  return (
    <ScrollView
      horizontal
      showsHorizontalScrollIndicator={false}
      style={styles.bleed}
      contentContainerStyle={styles.row}
    >
      {actions.map((action) => (
        <Pressable
          key={action.label}
          accessibilityRole="button"
          accessibilityLabel={action.label}
          onPress={action.onPress}
          style={({ pressed }) => [
            styles.chip,
            {
              backgroundColor: pressed ? colors.surfaceHigh : colors.surface,
              borderColor: colors.line,
            },
          ]}
        >
          <Ionicons name={action.icon} size={15} color={colors.accent} />
          <AppText variant="label">{action.label}</AppText>
        </Pressable>
      ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  // Cancel the screen gutter so the row can run to the edge, then restore it
  // as content padding.
  bleed: { marginHorizontal: -gutter },
  row: { paddingHorizontal: gutter, gap: spacing.sm, alignItems: 'center' },
  chip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    minHeight: touchTarget,
    paddingHorizontal: spacing.lg,
    borderRadius: radius.pill,
    borderWidth: StyleSheet.hairlineWidth,
  },
});
