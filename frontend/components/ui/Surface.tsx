import React from 'react';
import { Pressable, StyleSheet, View, type ViewProps, type ViewStyle } from 'react-native';
import { focusShadow, radius, spacing } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';

/** Which rung of the surface ladder this panel sits on. */
export type SurfaceLevel = 'flat' | 'raised' | 'high';

interface SurfaceProps extends ViewProps {
  level?: SurfaceLevel;
  onPress?: () => void;
  /** Adds the soft shadow in light themes. Reserve it for the focus card. */
  elevated?: boolean;
  padded?: boolean;
  accessibilityLabel?: string;
}

/**
 * The one container primitive. Depth is expressed by moving up the surface
 * ladder and by a hairline border — never by stacking shadows.
 */
export function Surface({
  level = 'flat',
  onPress,
  elevated = false,
  padded = true,
  style,
  children,
  accessibilityLabel,
  ...props
}: SurfaceProps) {
  const { colors, isDark } = useTheme();

  const background = {
    flat: colors.surface,
    raised: colors.surfaceRaised,
    high: colors.surfaceHigh,
  }[level];

  const base: ViewStyle[] = [
    styles.surface,
    padded ? styles.padded : null,
    {
      backgroundColor: background,
      borderColor: level === 'high' ? colors.lineStrong : colors.line,
    },
    elevated ? focusShadow(isDark) : null,
    style as ViewStyle,
  ].filter(Boolean) as ViewStyle[];

  if (!onPress) {
    return (
      <View {...props} style={base}>
        {children}
      </View>
    );
  }

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      onPress={onPress}
      style={({ pressed }) => [...base, pressed && { backgroundColor: colors.surfaceHigh }]}
    >
      {children}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  surface: {
    borderWidth: StyleSheet.hairlineWidth,
    borderRadius: radius.lg,
  },
  padded: {
    padding: spacing.lg,
    gap: spacing.md,
  },
});
