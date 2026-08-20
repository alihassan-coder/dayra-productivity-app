import React from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { spacing, touchTarget } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';
import { AppText } from '@/components/ui/AppText';
import { Surface } from '@/components/ui/Surface';

export interface NavigationLink {
  label: string;
  caption: string;
  icon: keyof typeof Ionicons.glyphMap;
  onPress: () => void;
}

/**
 * Secondary destinations, collected into a single grouped panel with hairline
 * dividers. Loose full-width rows on the canvas read as leftovers; one grouped
 * object reads as a deliberate section.
 */
export function NavigationGroup({ links }: { links: NavigationLink[] }) {
  const { colors } = useTheme();
  return (
    <Surface level="flat" padded={false}>
      {links.map((link, index) => (
        <Pressable
          key={link.label}
          accessibilityRole="button"
          accessibilityLabel={`${link.label}. ${link.caption}`}
          onPress={link.onPress}
          style={({ pressed }) => [
            styles.row,
            index < links.length - 1 && {
              borderBottomWidth: StyleSheet.hairlineWidth,
              borderBottomColor: colors.line,
            },
            pressed && { backgroundColor: colors.surfaceHigh },
          ]}
        >
          <Ionicons name={link.icon} size={18} color={colors.inkMuted} />
          <View style={styles.copy}>
            <AppText variant="label">{link.label}</AppText>
            <AppText variant="caption" tone="subtle">
              {link.caption}
            </AppText>
          </View>
          <Ionicons name="chevron-forward" size={16} color={colors.inkSubtle} />
        </Pressable>
      ))}
    </Surface>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    minHeight: touchTarget + 16,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.md,
  },
  copy: { flex: 1, gap: 2 },
});
