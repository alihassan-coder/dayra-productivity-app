import React, { useState } from 'react';
import { Pressable, StyleSheet, TextInput, View, type TextInputProps } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { radius, spacing, type } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';
import { AppText } from './AppText';

export function TextField({ label, error, secureTextEntry, ...props }: TextInputProps & { label: string; error?: string }) {
  const { colors } = useTheme();
  const [visible, setVisible] = useState(false);
  return <View style={styles.wrap}>
    <AppText variant="label">{label}</AppText>
    <View style={[styles.field, { backgroundColor: colors.surface, borderColor: error ? colors.danger : colors.line }]}>
      <TextInput {...props} secureTextEntry={secureTextEntry && !visible} placeholderTextColor={colors.inkMuted} style={[styles.input, { color: colors.ink }]} />
      {secureTextEntry && <Pressable onPress={() => setVisible(v => !v)} accessibilityRole="button" accessibilityLabel={visible ? 'Hide password' : 'Show password'} hitSlop={10}>
        <Ionicons name={visible ? 'eye-off-outline' : 'eye-outline'} size={21} color={colors.inkMuted} />
      </Pressable>}
    </View>
    {error && <AppText variant="caption" style={{ color: colors.danger }}>{error}</AppText>}
  </View>;
}
const styles = StyleSheet.create({ wrap: { gap: spacing.sm }, field: { minHeight: 52, flexDirection: 'row', alignItems: 'center', borderWidth: 1, borderRadius: radius.md, paddingHorizontal: spacing.md }, input: { ...type.body, flex: 1, paddingVertical: spacing.md }, });
