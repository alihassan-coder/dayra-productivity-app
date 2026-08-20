import React from 'react';
import { StyleSheet, View } from 'react-native';
import { radius } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';
import { AppText } from './AppText';

function initials(name: string): string {
  const parts = name.split(/\s+/).filter(Boolean).slice(0, 2);
  return parts.map((part) => part[0]).join('').toUpperCase() || 'D';
}

/**
 * A quiet monogram. It sits on the surface ladder rather than filling with the
 * accent, so the accent stays reserved for actions.
 */
export function ProfileAvatar({ name, size = 42 }: { name: string; size?: number }) {
  const { colors } = useTheme();
  return (
    <View
      accessible
      accessibilityRole="image"
      accessibilityLabel={`${name}'s profile`}
      style={[
        styles.avatar,
        {
          width: size,
          height: size,
          borderRadius: radius.pill,
          backgroundColor: colors.surfaceHigh,
          borderColor: colors.lineStrong,
        },
      ]}
    >
      <AppText variant={size > 48 ? 'heading' : 'label'} tone="muted">
        {initials(name)}
      </AppText>
    </View>
  );
}

const styles = StyleSheet.create({
  avatar: {
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: StyleSheet.hairlineWidth,
  },
});
