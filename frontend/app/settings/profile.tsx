import React, { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { AppText } from '@/components/ui/AppText';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { ProfileAvatar } from '@/components/ui/ProfileAvatar';
import { Screen } from '@/components/ui/Screen';
import { TextField } from '@/components/ui/TextField';
import { radius, spacing } from '@/constants/theme';
import { useAuth } from '@/providers/AuthProvider';
import { type ThemeMode, useTheme } from '@/providers/ThemeProvider';
import { api, jsonBody } from '@/services/api';
import type { User } from '@/types/models';

const tones = ['calm', 'direct', 'encouraging', 'balanced'] as const;
const themes: Array<{ value: ThemeMode; label: string; caption: string }> = [
  { value: 'system', label: 'System', caption: 'Follow device' },
  { value: 'paper', label: 'Paper', caption: 'Warm & quiet' },
  { value: 'midnight', label: 'Midnight', caption: 'Deep blue' },
  { value: 'clay', label: 'Clay', caption: 'Soft warmth' },
  { value: 'light', label: 'Light', caption: 'Clean neutral' },
  { value: 'dark', label: 'Dark', caption: 'Low light' },
];

export default function Profile() {
  const { user, updateUser } = useAuth();
  const { colors, mode, setMode } = useTheme();
  const [name, setName] = useState(user?.name ?? '');
  const [username, setUsername] = useState(user?.username ?? '');
  const [timezone, setTimezone] = useState(user?.timezone ?? Intl.DateTimeFormat().resolvedOptions().timeZone);
  const [tone, setTone] = useState<User['ai_tone']>(user?.ai_tone ?? 'balanced');
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');

  const save = async () => {
    setSaving(true);
    setMessage('');
    try {
      const updated = await api<User>('/api/auth/me', { method: 'PATCH', body: jsonBody({ name: name.trim(), username: username.trim().toLowerCase() }) });
      await api('/api/preferences', { method: 'PATCH', body: jsonBody({ timezone, theme: mode, ai_tone: tone }) });
      updateUser({ ...updated, timezone, theme: mode, ai_tone: tone });
      setMessage('Your preferences are saved.');
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Could not save changes.');
    } finally {
      setSaving(false);
    }
  };

  return <Screen title="Profile" eyebrow="Your Dayra">
    <Card style={styles.identity}>
      <ProfileAvatar name={name || user?.name || 'Dayra user'} size={64} />
      <View style={{ flex: 1, gap: spacing.xs }}><AppText variant="heading">{name || 'Your profile'}</AppText><AppText muted>@{username || 'username'}</AppText></View>
    </Card>
    <TextField label="Name" value={name} onChangeText={setName} autoCapitalize="words" />
    <TextField label="Username" value={username} onChangeText={setUsername} autoCapitalize="none" />
    <TextField label="Timezone" value={timezone} onChangeText={setTimezone} autoCapitalize="none" />
    <View style={styles.section}><AppText variant="heading">Appearance</AppText><AppText muted>Pick a palette that feels good to return to.</AppText><View style={styles.themeGrid}>{themes.map(theme => <ThemeOption key={theme.value} {...theme} selected={mode === theme.value} onPress={() => setMode(theme.value)} />)}</View></View>
    <View style={styles.section}><AppText variant="heading">How Dayra speaks</AppText><View style={styles.choices}>{tones.map(value => <Choice key={value} label={value} selected={tone === value} onPress={() => setTone(value)} />)}</View></View>
    {message && <AppText style={{ color: message.startsWith('Your') ? colors.moss : colors.danger }}>{message}</AppText>}
    <Button title="Save profile" loading={saving} onPress={() => void save()} />
  </Screen>;
}

function ThemeOption({ label, caption, selected, onPress }: { label: string; caption: string; selected: boolean; onPress: () => void }) {
  const { colors } = useTheme();
  return <Pressable onPress={onPress} style={[styles.themeOption, { backgroundColor: selected ? colors.mossSoft : colors.surface, borderColor: selected ? colors.moss : colors.line }]}><AppText variant="label">{label}</AppText><AppText variant="caption" muted>{caption}</AppText></Pressable>;
}

function Choice({ label, selected, onPress }: { label: string; selected: boolean; onPress: () => void }) {
  const { colors } = useTheme();
  return <Pressable onPress={onPress} style={[styles.choice, { backgroundColor: selected ? colors.ink : colors.surface, borderColor: selected ? colors.ink : colors.line }]}><AppText variant="caption" style={{ color: selected ? colors.canvas : colors.ink, textTransform: 'capitalize' }}>{label}</AppText></Pressable>;
}

const styles = StyleSheet.create({ identity: { flexDirection: 'row', alignItems: 'center', gap: spacing.md }, section: { gap: spacing.sm }, themeGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }, themeOption: { width: '48%', minHeight: 70, borderWidth: 1, borderRadius: radius.md, padding: spacing.md, justifyContent: 'center', gap: spacing.xs }, choices: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm }, choice: { borderWidth: 1, borderRadius: radius.pill, paddingHorizontal: spacing.md, paddingVertical: spacing.sm } });
