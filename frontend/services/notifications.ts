import Constants from 'expo-constants';
import { Platform } from 'react-native';
import { api, jsonBody } from './api';

export async function registerForNotifications() {
  if (Constants.executionEnvironment === 'storeClient') {
    return {
      granted: true as const,
      configured: false as const,
      reason: 'Push notifications are unavailable in Expo Go on Android. Install a Dayra development build to test reminders and push delivery.',
    };
  }
  try {
    const Notifications = await import('expo-notifications');
    Notifications.setNotificationHandler({
      handleNotification: async () => ({ shouldShowBanner: true, shouldShowList: true, shouldPlaySound: false, shouldSetBadge: false }),
    });
    let permission = await Notifications.getPermissionsAsync();
    if (permission.status !== 'granted') permission = await Notifications.requestPermissionsAsync();
    if (permission.status !== 'granted') return { granted: false as const, configured: false as const };
    if (Platform.OS === 'android') {
      await Notifications.setNotificationChannelAsync('dayra-reminders', { name: 'Dayra reminders', importance: Notifications.AndroidImportance.DEFAULT, vibrationPattern: [0, 180] });
    }
    const token = (await Notifications.getExpoPushTokenAsync()).data;
    if (Platform.OS === 'ios' || Platform.OS === 'android') await api('/api/notifications/devices', { method: 'POST', body: jsonBody({ push_token: token, platform: Platform.OS }) });
    return { granted: true as const, token, configured: true as const };
  } catch (error) {
    return { granted: true as const, configured: false as const, reason: error instanceof Error ? error.message : 'Push notifications are not configured for this build.' };
  }
}
