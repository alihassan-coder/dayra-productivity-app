import React, { useState } from 'react';
import { router } from 'expo-router';
import { Screen } from '@/components/ui/Screen';
import { TextField } from '@/components/ui/TextField';
import { Button } from '@/components/ui/Button';
import { AppText } from '@/components/ui/AppText';
import { useAuth } from '@/providers/AuthProvider';
import { validateRegistration } from '@/utils/validation';

export default function Register() {
  const { register } = useAuth(); const [name, setName] = useState(''); const [username, setUsername] = useState(''); const [password, setPassword] = useState(''); const [confirm, setConfirm] = useState(''); const [error, setError] = useState(''); const [loading, setLoading] = useState(false);
  const submit = async () => { const clean = username.trim().toLowerCase(); const validationError = validateRegistration({ name, username, password, confirmPassword: confirm }); if (validationError) return setError(validationError); setLoading(true); setError(''); try { await register({ name: name.trim(), username: clean, password }); } catch (e) { setError(e instanceof Error ? e.message : 'Could not create your account.'); } finally { setLoading(false); } };
  return <Screen title="Make Dayra yours" eyebrow="One simple account"><AppText muted>No email needed. Your work stays tied to your username.</AppText><TextField label="Name" value={name} onChangeText={setName} autoCapitalize="words" textContentType="name" /><TextField label="Username" value={username} onChangeText={setUsername} autoCapitalize="none" autoCorrect={false} /><TextField label="Password" value={password} onChangeText={setPassword} secureTextEntry /><TextField label="Confirm password" value={confirm} onChangeText={setConfirm} secureTextEntry onSubmitEditing={() => void submit()} />{error && <AppText tone="danger">{error}</AppText>}<Button title="Create account" loading={loading} onPress={() => void submit()} /><Button title="Back to sign in" variant="quiet" onPress={() => router.push('/login')} /></Screen>;
}
