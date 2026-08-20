import React from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  RefreshControl,
  ScrollView,
  StyleSheet,
  View,
  type ViewProps,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { gutter, spacing } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';
import { AppText } from './AppText';

interface ScreenProps extends ViewProps {
  title?: string;
  eyebrow?: string;
  action?: React.ReactNode;
  refreshing?: boolean;
  onRefresh?: () => void;
  scroll?: boolean;
  /** Renders the title in the editorial serif. Reserved for the home screen. */
  serifTitle?: boolean;
  /** Screens that compose their own header pass their content here directly. */
  header?: React.ReactNode;
}

/** Clearance for the tab bar so the last row is never trapped under it. */
const TAB_BAR_CLEARANCE = 96;

export function Screen({
  children,
  title,
  eyebrow,
  action,
  refreshing,
  onRefresh,
  scroll = true,
  serifTitle = false,
  header,
  style,
}: ScreenProps) {
  const { colors } = useTheme();
  const hasHeader = Boolean(title || eyebrow || action || header);

  const content = (
    <View style={[styles.content, style]}>
      {hasHeader &&
        (header ?? (
          <View style={styles.header}>
            <View style={styles.headerCopy}>
              {eyebrow && (
                <AppText variant="eyebrow" tone="subtle">
                  {eyebrow.toUpperCase()}
                </AppText>
              )}
              {title && <AppText variant={serifTitle ? 'displaySerif' : 'title'}>{title}</AppText>}
            </View>
            {action}
          </View>
        ))}
      {children}
    </View>
  );

  return (
    <SafeAreaView edges={['top']} style={[styles.fill, { backgroundColor: colors.canvas }]}>
      <KeyboardAvoidingView
        style={styles.fill}
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      >
        {scroll ? (
          <ScrollView
            keyboardDismissMode="on-drag"
            keyboardShouldPersistTaps="handled"
            showsVerticalScrollIndicator={false}
            contentContainerStyle={styles.scroll}
            refreshControl={
              onRefresh ? (
                <RefreshControl
                  refreshing={Boolean(refreshing)}
                  onRefresh={onRefresh}
                  tintColor={colors.accent}
                  colors={[colors.accent]}
                  progressBackgroundColor={colors.surface}
                />
              ) : undefined
            }
          >
            {content}
          </ScrollView>
        ) : (
          content
        )}
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  scroll: { flexGrow: 1 },
  content: {
    flex: 1,
    paddingHorizontal: gutter,
    paddingTop: spacing.md,
    paddingBottom: spacing.xxxl + TAB_BAR_CLEARANCE,
    gap: spacing.xl,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    gap: spacing.lg,
  },
  headerCopy: { gap: spacing.sm, flex: 1 },
});
