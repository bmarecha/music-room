import React, { useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';

import {
  Error_message,
  Search_tracks,
  Vote_for_track,
  type MusicEvent,
  type Track,
} from './events.service';
import { eventStyles } from './events.styles';

interface SuggestTrackFormProps {
  event: MusicEvent;
  onSuccess: () => void;
}

export function Suggest_track_form({ event, onSuccess }: SuggestTrackFormProps) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<Track[]>([]);
  const [error, setError] = useState<string | null>(null);

  async function Search() {
    try {
      setResults(await Search_tracks(query.trim()));
      setError(null);
    } catch (err) {
      console.error('[Suggest_track_form] search failed:', err);
      setError(Error_message(err));
    }
  }

  async function Suggest(track: Track) {
    try {
      await Vote_for_track(event, track, 1);
      setQuery('');
      setResults([]);
      onSuccess();
    } catch (err) {
      console.error('[Suggest_track_form] suggest failed:', err);
      setError(Error_message(err));
    }
  }

  return (
    <View style={eventStyles.card}>
      <Text style={eventStyles.title}>Proposer un morceau</Text>
      <View style={eventStyles.row}>
        <TextInput
          style={[eventStyles.input, eventStyles.grow]}
          value={query}
          onChangeText={setQuery}
          onSubmitEditing={Search}
          placeholder="Titre ou artiste"
        />
        <Pressable style={eventStyles.button} onPress={Search} disabled={!query.trim()}>
          <Text style={eventStyles.buttonText}>Chercher</Text>
        </Pressable>
      </View>
      {error && <Text style={eventStyles.error}>{error}</Text>}
      {results.map((track) => (
        <Pressable key={track.id} style={eventStyles.row} onPress={() => Suggest(track)}>
          <View style={eventStyles.grow}>
            <Text style={eventStyles.text}>{track.title}</Text>
            <Text style={eventStyles.muted}>{track.artist}</Text>
          </View>
          <Text style={eventStyles.muted}>Proposer</Text>
        </Pressable>
      ))}
    </View>
  );
}
