import React, { useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';

import { Add_track, Error_message, Search_tracks, type Track } from './playlists.service';
import { playlistStyles as styles } from './playlists.styles';

interface AddTrackFormProps {
  playlistId: number;
  addedIds: string[];
  onSuccess: () => void;
}

export function Add_track_form({ playlistId, addedIds, onSuccess }: AddTrackFormProps) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<Track[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function Search() {
    if (!query.trim()) return;
    try {
      setError(null);
      setResults(await Search_tracks(query.trim()));
    } catch (err) {
      console.error('[Add_track_form] search failed:', err);
      setError(Error_message(err));
    }
  }

  async function Add(track: Track) {
    try {
      setError(null);
      await Add_track(playlistId, track);
      onSuccess();
    } catch (err) {
      console.error('[Add_track_form] add failed:', err);
      setError(Error_message(err));
    }
  }

  return (
    <View style={styles.card}>
      <Text style={styles.title}>Ajouter un titre</Text>
      <View style={styles.row}>
        <TextInput
          style={[styles.input, styles.grow]}
          value={query}
          onChangeText={setQuery}
          onSubmitEditing={Search}
          returnKeyType="search"
          placeholder="Titre ou artiste"
          placeholderTextColor="#aaa"
        />
        <Pressable
          style={[styles.button, !query.trim() && styles.disabled]}
          onPress={Search}
          disabled={!query.trim()}
        >
          <Text style={styles.buttonText}>Chercher</Text>
        </Pressable>
      </View>
      {error && <Text style={styles.error}>{error}</Text>}
      {results?.length === 0 && <Text style={styles.muted}>Aucun résultat</Text>}
      {results?.map((track) => {
        const isAdded = addedIds.includes(track.id);
        return (
          <View key={track.id} style={styles.row}>
            <View style={styles.grow}>
              <Text style={styles.text}>{track.title}</Text>
              <Text style={styles.muted}>{track.artist}</Text>
            </View>
            <Pressable
              style={[styles.outlineButton, isAdded && styles.disabled]}
              onPress={() => Add(track)}
              disabled={isAdded}
            >
              <Text style={styles.outlineText}>{isAdded ? 'Ajouté' : 'Ajouter'}</Text>
            </Pressable>
          </View>
        );
      })}
    </View>
  );
}
