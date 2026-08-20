import React from 'react';
import { StyleSheet } from 'react-native';
import { Tabs } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { fontFamily } from '@/constants/theme';
import { useTheme } from '@/providers/ThemeProvider';

type IconName = keyof typeof Ionicons.glyphMap;

/** [inactive, active] — the filled variant marks the current tab. */
const ICONS: Record<string, [IconName, IconName]> = {
  index: ['today-outline', 'today'],
  tasks: ['checkmark-circle-outline', 'checkmark-circle'],
  conversation: ['chatbubble-ellipses-outline', 'chatbubble-ellipses'],
  goals: ['flag-outline', 'flag'],
  insights: ['pulse-outline', 'pulse'],
};

export default function TabsLayout() {
  const { colors } = useTheme();

  return (
    <Tabs
      screenOptions={({ route }) => ({
        headerShown: false,
        tabBarActiveTintColor: colors.accent,
        tabBarInactiveTintColor: colors.inkSubtle,
        tabBarStyle: {
          backgroundColor: colors.canvas,
          borderTopColor: colors.line,
          borderTopWidth: StyleSheet.hairlineWidth,
          height: 82,
          paddingTop: 10,
          paddingBottom: 14,
        },
        tabBarLabelStyle: { fontFamily: fontFamily.sansMedium, fontSize: 11, letterSpacing: 0.1 },
        tabBarIcon: ({ focused, color, size }) => {
          const [inactive, active] = ICONS[route.name] ?? ICONS.index!;
          return <Ionicons name={focused ? active : inactive} color={color} size={size - 2} />;
        },
      })}
    >
      <Tabs.Screen name="index" options={{ title: 'Today' }} />
      <Tabs.Screen name="tasks" options={{ title: 'Tasks' }} />
      <Tabs.Screen name="conversation" options={{ title: 'Dayra' }} />
      <Tabs.Screen name="goals" options={{ title: 'Goals' }} />
      <Tabs.Screen name="insights" options={{ title: 'Insights' }} />
    </Tabs>
  );
}
