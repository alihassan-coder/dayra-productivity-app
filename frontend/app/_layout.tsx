import React, { useEffect } from 'react';
import { Stack, router, useSegments } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import Constants from 'expo-constants';
import { useFonts } from 'expo-font';
import { Inter_400Regular, Inter_500Medium, Inter_600SemiBold } from '@expo-google-fonts/inter';
import { InstrumentSerif_400Regular } from '@expo-google-fonts/instrument-serif';
import { AuthProvider, useAuth } from '@/providers/AuthProvider';
import { ThemeProvider, useTheme } from '@/providers/ThemeProvider';
import { fontFamily } from '@/constants/theme';
import { LoadingState } from '@/components/ui/States';

function Navigation() {
  const { user, loading } = useAuth();
  const { colors, isDark, setMode } = useTheme();
  const segments = useSegments();
  // Gate the first paint on the typefaces. Rendering before they resolve shows
  // the system font for a frame and then reflows every line of text.
  const [fontsLoaded] = useFonts({
    Inter_400Regular,
    Inter_500Medium,
    Inter_600SemiBold,
    InstrumentSerif_400Regular,
  });
  useEffect(() => {
    if (loading) return;
    const inAuth = segments[0] === '(auth)';
    if (!user && !inAuth) router.replace('/welcome');
    if (user && inAuth) router.replace('/(tabs)');
  }, [user, loading, segments]);
  useEffect(() => { if (user?.theme) setMode(user.theme); }, [user?.theme, setMode]);
  useEffect(() => {
    // Android remote notifications are deliberately unavailable in Expo Go.
    // Loading the native notification module only in a development/standalone
    // build keeps the rest of the app usable while testing with Expo Go.
    if (Constants.executionEnvironment === 'storeClient') return;
    let cancelled = false;
    let subscription: { remove: () => void } | undefined;
    void import('expo-notifications').then(Notifications => {
      if (cancelled) return;
      subscription = Notifications.addNotificationResponseReceivedListener(response => {
        const url = response.notification.request.content.data?.url;
        if (typeof url === 'string' && url.startsWith('/')) router.push(url as never);
      });
    }).catch(() => undefined);
    return () => { cancelled = true; subscription?.remove(); };
  }, []);
  if (loading || !fontsLoaded) return <LoadingState label="Opening Dayra…" />;
  return <>
    <StatusBar style={isDark ? 'light' : 'dark'} />
    <Stack screenOptions={{ headerStyle: { backgroundColor: colors.canvas }, headerTintColor: colors.ink, headerShadowVisible: false, headerBackTitle: 'Back', headerTitleStyle: { fontFamily: fontFamily.sansSemibold, fontSize: 17 }, contentStyle: { backgroundColor: colors.canvas } }}>
      <Stack.Screen name="index" options={{ headerShown: false }} />
      <Stack.Screen name="(auth)" options={{ headerShown: false }} />
      <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
      <Stack.Screen name="tasks/[id]" options={{ title: 'Task' }} />
      <Stack.Screen name="tasks/new" options={{ title: 'New task', presentation: 'modal' }} />
      <Stack.Screen name="goals/[id]" options={{ title: 'Goal' }} />
      <Stack.Screen name="goals/new" options={{ title: 'New goal', presentation: 'modal' }} />
      <Stack.Screen name="projects/index" options={{ title: 'Projects' }} />
      <Stack.Screen name="projects/[id]" options={{ title: 'Project' }} />
      <Stack.Screen name="projects/new" options={{ title: 'New project', presentation: 'modal' }} />
      <Stack.Screen name="reviews/daily" options={{ title: 'Daily review' }} />
      <Stack.Screen name="reviews/weekly" options={{ title: 'Weekly review' }} />
      <Stack.Screen name="settings/index" options={{ title: 'Settings' }} />
      <Stack.Screen name="settings/profile" options={{ title: 'Profile' }} />
      <Stack.Screen name="settings/notifications" options={{ title: 'Notifications' }} />
      <Stack.Screen name="memories" options={{ title: 'Memory' }} />
      <Stack.Screen name="history" options={{ title: 'History' }} />
      <Stack.Screen name="voice" options={{ headerShown: false, presentation: 'fullScreenModal' }} />
      <Stack.Screen name="stuck" options={{ title: "I'm stuck", presentation: 'modal' }} />
    </Stack>
  </>;
}
export default function RootLayout() { return <ThemeProvider><AuthProvider><Navigation /></AuthProvider></ThemeProvider>; }
