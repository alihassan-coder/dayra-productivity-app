import React from 'react';
import { Text, type TextProps, type TextStyle } from 'react-native';
import { type as typeScale, type TypeVariant } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';

export type AppTextTone = 'default' | 'muted' | 'subtle' | 'accent' | 'danger' | 'success';

interface AppTextProps extends TextProps {
  variant?: TypeVariant;
  tone?: AppTextTone;
  /** Shorthand for `tone="muted"`, kept so existing screens keep working. */
  muted?: boolean;
}

export function AppText({ variant = 'body', tone, muted, style, ...props }: AppTextProps) {
  const { colors } = useTheme();
  const resolvedTone: AppTextTone = tone ?? (muted ? 'muted' : 'default');
  const color = {
    default: colors.ink,
    muted: colors.inkMuted,
    subtle: colors.inkSubtle,
    accent: colors.accent,
    danger: colors.danger,
    success: colors.success,
  }[resolvedTone];

  return <Text {...props} style={[typeScale[variant] as TextStyle, { color }, style]} />;
}
