import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { api, jsonBody, sessionStore, setUnauthorizedHandler } from '@/services/api';
import type { User } from '@/types/models';

type Credentials = { username: string; password: string };
type Registration = Credentials & { name: string };
type AuthContextValue = {
  user: User | null; loading: boolean;
  login: (input: Credentials) => Promise<void>;
  register: (input: Registration) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  updateUser: (next: User) => void;
};
const AuthContext = createContext<AuthContextValue | null>(null);

interface AuthResponse { access_token: string; refresh_token?: string; user?: User }

export function AuthProvider({ children }: React.PropsWithChildren) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const clear = useCallback(() => setUser(null), []);
  const refreshUser = useCallback(async () => {
    const [profile, preferences] = await Promise.all([api<User>('/api/auth/me'), api<Pick<User, 'timezone' | 'theme' | 'ai_tone'>>('/api/preferences')]);
    setUser({ ...profile, ...preferences });
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(clear);
    sessionStore.getAccess().then((token) => token ? refreshUser() : undefined).catch(clear).finally(() => setLoading(false));
  }, [clear, refreshUser]);

  const authenticate = useCallback(async (path: string, input: Credentials | Registration) => {
    const result = await api<AuthResponse>(path, { method: 'POST', body: jsonBody(input), auth: false });
    await sessionStore.save(result.access_token, result.refresh_token);
    await refreshUser();
  }, [refreshUser]);

  const logout = useCallback(async () => {
    try { const refreshToken = await sessionStore.getRefresh(); if (refreshToken) await api('/api/auth/logout', { method: 'POST', body: jsonBody({ refresh_token: refreshToken }) }); } catch { /* local logout must always work */ }
    await sessionStore.clear();
    setUser(null);
  }, []);

  const value = useMemo(() => ({ user, loading, login: (v: Credentials) => authenticate('/api/auth/login', v), register: (v: Registration) => authenticate('/api/auth/register', v), logout, refreshUser, updateUser: setUser }), [user, loading, authenticate, logout, refreshUser]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth must be used inside AuthProvider');
  return value;
}
