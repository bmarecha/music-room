import { Redirect, Slot } from 'expo-router';
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { Player_bar } from '@/components/player/Player_bar';
import { useAuth } from '@/context/AuthContext';
import { PlayerProvider } from '@/context/PlayerContext';

export default function AppLayout() {
  const { isLoading, isAuthenticated, isEmailPending } = useAuth();

  if (isLoading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#6C47FF" />
      </View>
    );
  }

  if (!isAuthenticated) {
    return <Redirect href="/login" />;
  }

  if (isEmailPending) {
    return <Redirect href="/verify-email" />;
  }

  return (
    <PlayerProvider>
      <View style={styles.content}>
        <Slot />
      </View>
      <Player_bar />
    </PlayerProvider>
  );
}

const styles = StyleSheet.create({
  content: { flex: 1 },
  center: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#ffffff',
  },
});
