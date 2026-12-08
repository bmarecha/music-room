import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { usePlayer } from '@/context/PlayerContext';

export function Player_bar() {
  const { current, isPlaying, error, Toggle, Next, Stop } = usePlayer();

  if (!current) return null;

  return (
    <View style={styles.bar}>
      <View style={styles.info}>
        <Text style={styles.title} numberOfLines={1}>
          {current.title}
        </Text>
        <Text style={error ? styles.error : styles.artist} numberOfLines={1}>
          {error ?? current.artist}
        </Text>
      </View>
      <Pressable style={styles.button} onPress={Toggle}>
        <Text style={styles.buttonText}>{isPlaying ? 'Pause' : 'Lecture'}</Text>
      </Pressable>
      <Pressable style={styles.button} onPress={Next}>
        <Text style={styles.buttonText}>Suivant</Text>
      </Pressable>
      <Pressable style={styles.button} onPress={Stop}>
        <Text style={styles.buttonText}>✕</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  bar: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    padding: 12,
    paddingBottom: 24,
    backgroundColor: '#fff',
    borderTopWidth: 1,
    borderColor: '#eee',
  },
  info: { flex: 1 },
  title: { fontSize: 14, fontWeight: '700', color: '#111' },
  artist: { fontSize: 12, color: '#777' },
  error: { fontSize: 12, color: '#ff4d4f' },
  button: {
    backgroundColor: '#6C47FF',
    paddingHorizontal: 10,
    paddingVertical: 8,
    borderRadius: 8,
  },
  buttonText: { color: '#fff', fontWeight: '600', fontSize: 13 },
});
