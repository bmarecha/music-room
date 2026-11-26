import React, { useState } from 'react';
import { Pressable, Text, View } from 'react-native';

import {
  Error_message,
  Vote_for_track,
  type MusicEvent,
  type Track,
  type TrackScore,
} from './events.service';
import { eventStyles } from './events.styles';

interface TrackRankingProps {
  event: MusicEvent;
  ranking: TrackScore[];
  onSuccess: () => void;
}

export function Track_ranking({ event, ranking, onSuccess }: TrackRankingProps) {
  const [error, setError] = useState<string | null>(null);

  async function Vote(track: Track, value: number) {
    try {
      await Vote_for_track(event, track, value);
      setError(null);
      onSuccess();
    } catch (err) {
      console.error('[Track_ranking] vote failed:', err);
      setError(Error_message(err));
    }
  }

  return (
    <View style={eventStyles.card}>
      <Text style={eventStyles.title}>File d&apos;attente</Text>
      {ranking.length === 0 && <Text style={eventStyles.muted}>Proposez le premier morceau</Text>}
      {error && <Text style={eventStyles.error}>{error}</Text>}
      {ranking.map((item, index) => (
        <View key={item.track.id} style={eventStyles.row}>
          <Text style={eventStyles.muted}>{index + 1}</Text>
          <View style={eventStyles.grow}>
            <Text style={eventStyles.text}>{item.track.title}</Text>
            <Text style={eventStyles.muted}>{item.track.artist}</Text>
          </View>
          <Pressable style={eventStyles.choice} onPress={() => Vote(item.track, -1)}>
            <Text>−</Text>
          </Pressable>
          <Text style={eventStyles.title}>{item.score}</Text>
          <Pressable style={eventStyles.choice} onPress={() => Vote(item.track, 1)}>
            <Text>+</Text>
          </Pressable>
        </View>
      ))}
    </View>
  );
}
