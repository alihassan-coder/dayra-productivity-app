import React, { useState } from 'react';
import { router } from 'expo-router';
import { Screen } from '@/components/ui/Screen';
import { TextField } from '@/components/ui/TextField';
import { Button } from '@/components/ui/Button';
import { AppText } from '@/components/ui/AppText';
import { useAuth } from '@/providers/AuthProvider';
import { ApiError } from '@/services/api';

export default function Login() {
  const { login } = useAuth(); const [username, setUsername] = useState(''); const [password, setPassword] = useState(''); const [error, setError] = useState(''); const [loading, setLoading] = useState(false);
  const submit = async () => { if (!username.trim() || !password) return setError('Enter your username and password.'); setLoading(true); setError(''); try { await login({ username: username.trim(), password }); } catch (e) { setError(e instanceof ApiError && e.status === 401 ? 'Username or password is incorrect.' : e instanceof Error ? e.message : 'Could not sign in.'); } finally { setLoading(false); } };
  return <Screen title="Welcome back" eyebrow="Dayra"><AppText muted>Sign in to continue where you left off.</AppText><TextField label="Username" value={username} onChangeText={setUsername} autoCapitalize="none" autoCorrect={false} textContentType="username" /><TextField label="Password" value={password} onChangeText={setPassword} secureTextEntry textContentType="password" onSubmitEditing={() => void submit()} />{error && <AppText tone="danger">{error}</AppText>}<Button title="Sign in" loading={loading} onPress={() => void submit()} /><Button title="Create an account" variant="quiet" onPress={() => router.push('/register')} /></Screen>;
}
