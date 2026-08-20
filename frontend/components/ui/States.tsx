import React, { useEffect, useRef } from 'react';
import { ActivityIndicator, Animated, StyleSheet, View, type ViewStyle } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { motion, radius, spacing } from '@/constants/theme';
import { useReducedMotion } from '@/hooks/useReducedMotion';
import { useTheme } from '@/providers/ThemeProvider';
import { AppText } from './AppText';
import { Button } from './Button';

export function LoadingState({ label = 'Getting things ready…' }: { label?: string }) {
  const { colors } = useTheme();
  return (
    <View style={styles.state} accessibilityRole="progressbar" accessibilityLabel={label}>
      <ActivityIndicator color={colors.accent} />
      <AppText tone="muted">{label}</AppText>
    </View>
  );
}

interface EmptyStateProps {
  icon?: keyof typeof Ionicons.glyphMap;
  title: string;
  body: string;
  actionLabel?: string;
  onAction?: () => void;
}

export function EmptyState({ icon = 'leaf-outline', title, body, actionLabel, onAction }: EmptyStateProps) {
  const { colors } = useTheme();
  return (
    <View style={styles.state}>
      <View style={[styles.emptyGlyph, { backgroundColor: colors.accentSoft }]}>
        <Ionicons name={icon} size={22} color={colors.accent} />
      </View>
      <AppText variant="heading">{title}</AppText>
      <AppText tone="muted" style={styles.centered}>
        {body}
      </AppText>
      {actionLabel && onAction && <Button title={actionLabel} onPress={onAction} variant="secondary" compact />}
    </View>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  const { colors } = useTheme();
  return (
    <View style={styles.state}>
      <View style={[styles.emptyGlyph, { backgroundColor: colors.dangerSoft }]}>
        <Ionicons name="cloud-offline-outline" size={22} color={colors.danger} />
      </View>
      <AppText variant="heading">We couldn’t load this</AppText>
      <AppText tone="muted" style={styles.centered}>
        {message}
      </AppText>
      {onRetry && <Button title="Try again" onPress={onRetry} variant="secondary" compact />}
    </View>
  );
}

/**
 * A placeholder block that breathes while content loads. Skeletons keep the
 * page's real layout in place, so nothing jumps when the data arrives — a
 * spinner on an empty page cannot do that.
 */
export function Skeleton({ height, width, style }: { height: number; width?: ViewStyle['width']; style?: ViewStyle }) {
  const { colors } = useTheme();
  const reduceMotion = useReducedMotion();
  const pulse = useRef(new Animated.Value(0.55)).current;

  useEffect(() => {
    if (reduceMotion) {
      pulse.setValue(0.7);
      return;
    }
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(pulse, { toValue: 0.95, duration: motion.slow, useNativeDriver: true }),
        Animated.timing(pulse, { toValue: 0.55, duration: motion.slow, useNativeDriver: true }),
      ]),
    );
    loop.start();
    return () => loop.stop();
  }, [pulse, reduceMotion]);

  return (
    <Animated.View
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
      style={[
        { height, width: width ?? '100%', borderRadius: radius.sm, backgroundColor: colors.surfaceHigh, opacity: pulse },
        style,
      ]}
    />
  );
}

const styles = StyleSheet.create({
  state: {
    paddingVertical: spacing.xxl,
    paddingHorizontal: spacing.lg,
    gap: spacing.md,
    alignItems: 'center',
    justifyContent: 'center',
  },
  emptyGlyph: {
    width: 44,
    height: 44,
    borderRadius: radius.pill,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: spacing.xs,
  },
  centered: { textAlign: 'center', maxWidth: 300 },
});
