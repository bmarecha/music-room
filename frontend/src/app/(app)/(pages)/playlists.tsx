import { Stack } from 'expo-router';
import React, { useCallback, useEffect, useState } from 'react';
import { Pressable, SafeAreaView, ScrollView, Text, TextInput, View } from 'react-native';

import { Playlist_detail } from '@/components/playlists/Playlist_detail';
import {
  Create_playlist,
  Error_message,
  Get_playlists,
  type Playlist,
} from '@/components/playlists/playlists.service';
import { playlistStyles as styles } from '@/components/playlists/playlists.styles';
import { useAuth } from '@/context/AuthContext';

export default function PlaylistsScreen() {
  const { user } = useAuth();
  const [playlists, setPlaylists] = useState<Playlist[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [newName, setNewName] = useState('');
  const [error, setError] = useState<string | null>(null);

  const selected = playlists.find((playlist) => playlist.id === selectedId) ?? null;

  const Load_playlists = useCallback(async () => {
    try {
      setPlaylists(await Get_playlists());
      setError(null);
    } catch (err) {
      console.error('[PlaylistsScreen] load failed:', err);
      setError(Error_message(err));
    }
  }, []);

  useEffect(() => {
    Load_playlists();
  }, [Load_playlists]);

  async function Create() {
    if (!newName.trim()) return;
    try {
      const playlist = await Create_playlist(newName.trim());
      setNewName('');
      await Load_playlists();
      setSelectedId(playlist.id);
    } catch (err) {
      console.error('[PlaylistsScreen] create failed:', err);
      setError(Error_message(err));
    }
  }

  return (
    <SafeAreaView style={styles.screen}>
      <Stack.Screen options={{ title: selected?.title ?? 'Playlists' }} />
      <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
        {error && <Text style={styles.error}>{error}</Text>}

        {selected ? (
          <>
            <Pressable onPress={() => setSelectedId(null)}>
              <Text style={styles.link}>← Toutes les playlists</Text>
            </Pressable>
            <Playlist_detail
              key={selected.id}
              playlist={selected}
              isOwner={selected.creator_id === user?.id}
              onSuccess={Load_playlists}
            />
          </>
        ) : (
          <>
            <View style={styles.card}>
              <Text style={styles.title}>Nouvelle playlist</Text>
              <View style={styles.row}>
                <TextInput
                  style={[styles.input, styles.grow]}
                  value={newName}
                  onChangeText={setNewName}
                  onSubmitEditing={Create}
                  placeholder="Nom de la playlist"
                  placeholderTextColor="#aaa"
                />
                <Pressable
                  style={[styles.button, !newName.trim() && styles.disabled]}
                  onPress={Create}
                  disabled={!newName.trim()}
                >
                  <Text style={styles.buttonText}>Créer</Text>
                </Pressable>
              </View>
            </View>

            {playlists.length === 0 && (
              <Text style={styles.muted}>Aucune playlist pour le moment</Text>
            )}
            {playlists.map((playlist) => (
              <Pressable
                key={playlist.id}
                style={styles.card}
                onPress={() => setSelectedId(playlist.id)}
              >
                <Text style={styles.title}>{playlist.title}</Text>
                <Text style={styles.muted}>
                  {playlist.visibility === 'public' ? 'Publique' : 'Privée'}
                </Text>
              </Pressable>
            ))}
          </>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}
