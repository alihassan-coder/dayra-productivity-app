import React from 'react';
import { StyleSheet, View } from 'react-native';
import { router } from 'expo-router';
import { Screen } from '@/components/ui/Screen';
import { AppText } from '@/components/ui/AppText';
import { Button } from '@/components/ui/Button';
import { spacing } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';

export default function Welcome() {
  const { colors } = useTheme();
  return <Screen scroll={false} style={styles.page}>
    <View style={styles.mark}><View style={[styles.dot, { backgroundColor: colors.moss }]} /><AppText variant="heading">dayra</AppText></View>
    <View style={styles.copy}><AppText variant="display">A quieter way to get things done.</AppText><AppText muted>Talk through what matters. Dayra turns it into a clear plan, remembers the context, and checks in when it counts.</AppText></View>
    <View style={styles.actions}><Button title="Create my space" onPress={() => router.push('/register')} /><Button title="I already have an account" variant="quiet" onPress={() => router.push('/login')} /></View>
  </Screen>;
}
const styles = StyleSheet.create({ page: { justifyContent: 'space-between', paddingTop: spacing.xxl }, mark: { flexDirection: 'row', gap: spacing.sm, alignItems: 'center' }, dot: { width: 14, height: 14, borderRadius: 7 }, copy: { gap: spacing.lg, maxWidth: 360 }, actions: { gap: spacing.sm } });
