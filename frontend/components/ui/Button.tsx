import React from 'react';
import { ActivityIndicator, Pressable, StyleSheet, View } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { radius, spacing, touchTarget } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';
import { AppText } from './AppText';

export type ButtonVariant = 'primary' | 'secondary' | 'quiet' | 'danger';

interface ButtonProps {
  title: string;
  onPress: () => void;
  variant?: ButtonVariant;
  loading?: boolean;
  disabled?: boolean;
  icon?: keyof typeof Ionicons.glyphMap;
  accessibilityLabel?: string;
  /** Shrinks to its content instead of filling the row. */
  compact?: boolean;
}

export function Button({
  title,
  onPress,
  variant = 'primary',
  loading = false,
  disabled = false,
  icon,
  accessibilityLabel,
  compact = false,
}: ButtonProps) {
  const { colors } = useTheme();
  const inactive = disabled || loading;

  const palette = {
    primary: { background: colors.accent, border: colors.accent, foreground: colors.onAccent },
    secondary: { background: colors.surface, border: colors.lineStrong, foreground: colors.ink },
    quiet: { background: 'transparent', border: 'transparent', foreground: colors.accent },
    danger: { background: colors.dangerSoft, border: colors.dangerSoft, foreground: colors.danger },
  }[variant];

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel ?? title}
      accessibilityState={{ disabled: inactive, busy: loading }}
      disabled={inactive}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        compact ? styles.compact : null,
        {
          backgroundColor: pressed && variant === 'primary' ? colors.accentPressed : palette.background,
          borderColor: pressed && variant === 'primary' ? colors.accentPressed : palette.border,
          opacity: inactive ? 0.45 : pressed ? 0.9 : 1,
        },
      ]}
    >
      {loading ? (
        <ActivityIndicator color={palette.foreground} />
      ) : (
        <View style={styles.content}>
          {icon && <Ionicons name={icon} size={18} color={palette.foreground} />}
          <AppText variant="label" style={{ color: palette.foreground }}>
            {title}
          </AppText>
        </View>
      )}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    minHeight: touchTarget + 6,
    borderRadius: radius.md,
    borderWidth: StyleSheet.hairlineWidth,
    paddingHorizontal: spacing.lg,
    alignItems: 'center',
    justifyContent: 'center',
  },
  compact: {
    minHeight: touchTarget,
    alignSelf: 'flex-start',
    paddingHorizontal: spacing.md,
  },
  content: { flexDirection: 'row', gap: spacing.sm, alignItems: 'center' },
});
