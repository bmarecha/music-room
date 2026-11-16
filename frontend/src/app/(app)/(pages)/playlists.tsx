import React, { useState } from 'react';
import {
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { Stack } from 'expo-router';

interface Track {
  id: number;
  title: string;
  artist: string;
}

interface Playlist {
  id: number;
  name: string;
  isPublic: boolean;
  tracks: Track[];
}

const INITIAL_PLAYLISTS: Playlist[] = [
  {
    id: 1,
    name: 'Road trip',
    isPublic: true,
    tracks: [
      { id: 1, title: 'Take On Me', artist: 'a-ha' },
      { id: 2, title: 'Dreams', artist: 'Fleetwood Mac' },
    ],
  },
  {
    id: 2,
    name: 'Focus',
    isPublic: false,
    tracks: [{ id: 3, title: 'Weightless', artist: 'Marconi Union' }],
  },
];

export default function PlaylistsScreen() {
  const [playlists, setPlaylists] = useState<Playlist[]>(INITIAL_PLAYLISTS);
  const [selectedId, setSelectedId] = useState<number | null>(null);

  const [newName, setNewName] = useState('');
  const [trackTitle, setTrackTitle] = useState('');
  const [trackArtist, setTrackArtist] = useState('');
  const [isRenaming, setIsRenaming] = useState(false);
  const [renameValue, setRenameValue] = useState('');

  const selected = playlists.find((p) => p.id === selectedId) ?? null;

  const updatePlaylist = (id: number, change: (p: Playlist) => Playlist) => {
    setPlaylists((prev) => prev.map((p) => (p.id === id ? change(p) : p)));
  };

  const handleOpen = (id: number) => {
    setSelectedId(id);
    setTrackTitle('');
    setTrackArtist('');
    setIsRenaming(false);
  };

  const handleCreate = () => {
    const name = newName.trim();
    if (!name) return;
    const playlist: Playlist = { id: Date.now(), name, isPublic: false, tracks: [] };
    setPlaylists((prev) => [...prev, playlist]);
    setNewName('');
    handleOpen(playlist.id);
  };

  const handleDelete = (id: number) => {
    setPlaylists((prev) => prev.filter((p) => p.id !== id));
    setSelectedId(null);
  };

  const handleStartRename = (playlist: Playlist) => {
    setRenameValue(playlist.name);
    setIsRenaming(true);
  };

  const handleSaveRename = (id: number) => {
    const name = renameValue.trim();
    if (!name) return;
    updatePlaylist(id, (p) => ({ ...p, name }));
    setIsRenaming(false);
  };

  const handleAddTrack = (id: number) => {
    const title = trackTitle.trim();
    if (!title) return;
    const track: Track = { id: Date.now(), title, artist: trackArtist.trim() || 'Artiste inconnu' };
    updatePlaylist(id, (p) => ({ ...p, tracks: [...p.tracks, track] }));
    setTrackTitle('');
    setTrackArtist('');
  };

  const handleRemoveTrack = (playlistId: number, trackId: number) => {
    updatePlaylist(playlistId, (p) => ({
      ...p,
      tracks: p.tracks.filter((t) => t.id !== trackId),
    }));
  };

  if (selected) {
    return (
      <SafeAreaView style={styles.screen}>
        <Stack.Screen options={{ title: selected.name }} />
        <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
          <Pressable style={styles.backLink} onPress={() => setSelectedId(null)}>
            <Text style={styles.backLinkText}>← Toutes les playlists</Text>
          </Pressable>

          <View style={styles.card}>
            <View style={styles.headerRow}>
              {isRenaming ? (
                <TextInput
                  style={[styles.input, styles.flex]}
                  value={renameValue}
                  onChangeText={setRenameValue}
                  autoFocus
                  onSubmitEditing={() => handleSaveRename(selected.id)}
                />
              ) : (
                <Text style={[styles.bigTitle, styles.flex]}>{selected.name}</Text>
              )}
              {isRenaming ? (
                <>
                  <Pressable style={styles.cancelBtn} onPress={() => setIsRenaming(false)}>
                    <Text style={styles.cancelBtnText}>Annuler</Text>
                  </Pressable>
                  <Pressable
                    style={[styles.actionBtn, !renameValue.trim() && styles.btnDisabled]}
                    onPress={() => handleSaveRename(selected.id)}
                    disabled={!renameValue.trim()}
                  >
                    <Text style={styles.actionBtnText}>Enregistrer</Text>
                  </Pressable>
                </>
              ) : (
                <Pressable style={styles.cancelBtn} onPress={() => handleStartRename(selected)}>
                  <Text style={styles.cancelBtnText}>Renommer</Text>
                </Pressable>
              )}
            </View>

            <View style={styles.headerRow}>
              <View style={styles.badge}>
                <Text style={styles.badgeText}>{selected.isPublic ? 'Publique' : 'Privée'}</Text>
              </View>
              <Text style={[styles.subtitle, styles.flex]}>
                {selected.tracks.length} titre{selected.tracks.length > 1 ? 's' : ''}
              </Text>
              <Pressable
                style={styles.cancelBtn}
                onPress={() => updatePlaylist(selected.id, (p) => ({ ...p, isPublic: !p.isPublic }))}
              >
                <Text style={styles.cancelBtnText}>
                  Rendre {selected.isPublic ? 'privée' : 'publique'}
                </Text>
              </Pressable>
            </View>
          </View>

          <View style={styles.card}>
            <Text style={styles.title}>Titres</Text>
            {selected.tracks.length === 0 && <Text style={styles.emptyText}>Aucun titre</Text>}
            {selected.tracks.map((track, index) => (
              <View key={track.id} style={styles.trackRow}>
                <Text style={styles.trackIndex}>{index + 1}</Text>
                <View style={styles.flex}>
                  <Text style={styles.trackTitle}>{track.title}</Text>
                  <Text style={styles.subtitle}>{track.artist}</Text>
                </View>
                <Pressable onPress={() => handleRemoveTrack(selected.id, track.id)}>
                  <Text style={styles.removeText}>Retirer</Text>
                </Pressable>
              </View>
            ))}
          </View>

          <View style={styles.card}>
            <Text style={styles.title}>Ajouter un titre</Text>
            <TextInput
              style={styles.input}
              value={trackTitle}
              onChangeText={setTrackTitle}
              placeholder="Titre"
              placeholderTextColor="#aaa"
            />
            <TextInput
              style={styles.input}
              value={trackArtist}
              onChangeText={setTrackArtist}
              placeholder="Artiste"
              placeholderTextColor="#aaa"
              onSubmitEditing={() => handleAddTrack(selected.id)}
            />
            <Pressable
              style={[styles.actionBtn, !trackTitle.trim() && styles.btnDisabled]}
              onPress={() => handleAddTrack(selected.id)}
              disabled={!trackTitle.trim()}
            >
              <Text style={styles.actionBtnText}>Ajouter</Text>
            </Pressable>
          </View>

          <Pressable style={styles.dangerBtn} onPress={() => handleDelete(selected.id)}>
            <Text style={styles.dangerBtnText}>Supprimer la playlist</Text>
          </Pressable>
        </ScrollView>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.screen}>
      <Stack.Screen options={{ title: 'Playlists' }} />
      <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
        <View style={styles.card}>
          <Text style={styles.title}>Nouvelle playlist</Text>
          <View style={styles.row}>
            <TextInput
              style={[styles.input, styles.flex]}
              value={newName}
              onChangeText={setNewName}
              placeholder="Nom de la playlist"
              placeholderTextColor="#aaa"
              onSubmitEditing={handleCreate}
            />
            <Pressable
              style={[styles.actionBtn, !newName.trim() && styles.btnDisabled]}
              onPress={handleCreate}
              disabled={!newName.trim()}
            >
              <Text style={styles.actionBtnText}>Créer</Text>
            </Pressable>
          </View>
        </View>

        {playlists.length === 0 && (
          <Text style={styles.emptyText}>Aucune playlist pour le moment</Text>
        )}

        {playlists.map((playlist) => (
          <Pressable key={playlist.id} style={styles.card} onPress={() => handleOpen(playlist.id)}>
            <View style={styles.headerRow}>
              <View style={styles.flex}>
                <Text style={styles.title}>{playlist.name}</Text>
                <Text style={styles.subtitle}>
                  {playlist.tracks.length} titre{playlist.tracks.length > 1 ? 's' : ''}
                </Text>
              </View>
              <View style={styles.badge}>
                <Text style={styles.badgeText}>{playlist.isPublic ? 'Publique' : 'Privée'}</Text>
              </View>
              <Text style={styles.chevron}>›</Text>
            </View>
          </Pressable>
        ))}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: '#f7f7f9' },
  flex: { flex: 1 },
  container: { padding: 16, paddingBottom: 32 },
  card: {
    backgroundColor: '#fff',
    padding: 16,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: '#eee',
    gap: 12,
    marginBottom: 12,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  headerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  backLink: {
    alignSelf: 'flex-start',
    paddingVertical: 4,
    marginBottom: 12,
  },
  backLinkText: {
    color: '#6C47FF',
    fontSize: 14,
    fontWeight: '600',
  },
  title: {
    fontSize: 15,
    fontWeight: '700',
    color: '#111',
  },
  bigTitle: {
    fontSize: 20,
    fontWeight: '700',
    color: '#111',
  },
  subtitle: {
    fontSize: 13,
    color: '#888',
  },
  chevron: {
    color: '#888',
    fontSize: 22,
  },
  badge: {
    backgroundColor: '#f2f0ff',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
  },
  badgeText: {
    color: '#6C47FF',
    fontSize: 12,
    fontWeight: '500',
  },
  input: {
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 8,
    padding: 10,
    color: '#111',
    fontSize: 15,
    backgroundColor: '#fafafa',
  },
  trackRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  trackIndex: {
    width: 20,
    color: '#888',
    fontSize: 13,
    textAlign: 'center',
  },
  trackTitle: {
    fontSize: 15,
    color: '#333',
  },
  removeText: {
    color: '#ff4d4f',
    fontSize: 13,
    fontWeight: '500',
  },
  emptyText: {
    color: '#888',
    fontStyle: 'italic',
    textAlign: 'center',
  },
  actionBtn: {
    backgroundColor: '#6C47FF',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
    justifyContent: 'center',
    alignItems: 'center',
  },
  btnDisabled: {
    backgroundColor: '#b5a3ff',
  },
  actionBtnText: {
    color: '#fff',
    fontWeight: '600',
    fontSize: 13,
  },
  cancelBtn: {
    paddingHorizontal: 10,
    paddingVertical: 8,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#ddd',
  },
  cancelBtnText: {
    color: '#666',
    fontWeight: '500',
    fontSize: 13,
  },
  dangerBtn: {
    alignItems: 'center',
    paddingHorizontal: 10,
    paddingVertical: 10,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: '#ff4d4f',
  },
  dangerBtnText: {
    color: '#ff4d4f',
    fontWeight: '500',
    fontSize: 13,
  },
});
