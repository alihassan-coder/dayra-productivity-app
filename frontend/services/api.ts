import * as SecureStore from 'expo-secure-store';

const rawBaseUrl = process.env.EXPO_PUBLIC_API_URL?.trim();
export const API_BASE_URL = (rawBaseUrl || 'http://localhost:8000').replace(/\/$/, '');
const ACCESS_KEY = 'dayra.access-token';
const REFRESH_KEY = 'dayra.refresh-token';

export class ApiError extends Error {
  constructor(message: string, public status: number, public details?: unknown) {
    super(message);
  }
}

export const sessionStore = {
  getAccess: () => SecureStore.getItemAsync(ACCESS_KEY),
  getRefresh: () => SecureStore.getItemAsync(REFRESH_KEY),
  async save(access: string, refresh?: string) {
    await SecureStore.setItemAsync(ACCESS_KEY, access);
    if (refresh) await SecureStore.setItemAsync(REFRESH_KEY, refresh);
  },
  async clear() {
    await Promise.all([SecureStore.deleteItemAsync(ACCESS_KEY), SecureStore.deleteItemAsync(REFRESH_KEY)]);
  },
};

type RequestOptions = RequestInit & { auth?: boolean; retry?: boolean };
let onUnauthorized: (() => void) | undefined;
export const setUnauthorizedHandler = (handler: () => void) => { onUnauthorized = handler; };

async function parseResponse(response: Response): Promise<unknown> {
  const contentType = response.headers.get('content-type') ?? '';
  if (response.status === 204) return undefined;
  if (!contentType.includes('application/json')) return response.text();
  const value = await response.json() as unknown;
  if (value && typeof value === 'object' && 'items' in value && Array.isArray((value as { items: unknown }).items)) return (value as { items: unknown[] }).items;
  return value;
}

export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { auth = true, retry = true, headers, ...rest } = options;
  const token = auth ? await sessionStore.getAccess() : null;
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      headers: { Accept: 'application/json', ...(rest.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), ...(token ? { Authorization: `Bearer ${token}` } : {}), ...headers },
    });
    if (response.status === 401 && auth && retry) {
      const refresh = await sessionStore.getRefresh();
      if (refresh) {
        const refreshed = await api<{ access_token: string; refresh_token?: string }>('/api/auth/refresh', { method: 'POST', body: JSON.stringify({ refresh_token: refresh }), auth: false, retry: false });
        await sessionStore.save(refreshed.access_token, refreshed.refresh_token ?? refresh);
        return api<T>(path, { ...options, retry: false });
      }
      await sessionStore.clear();
      onUnauthorized?.();
    }
    const body = await parseResponse(response);
    if (!response.ok) {
      const detail = typeof body === 'object' && body && 'detail' in body ? String((body as { detail: unknown }).detail) : undefined;
      throw new ApiError(detail || `Request failed (${response.status}).`, response.status, body);
    }
    return body as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError('Dayra could not reach the server. Check your connection and try again.', 0, error);
  }
}

export const jsonBody = (value: unknown) => JSON.stringify(value);
