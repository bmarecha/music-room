import React from 'react';
import { Pressable, Text, View } from 'react-native';

import { Event_key, usePlayer, type Advance } from '@/context/PlayerContext';

import { Play_next_track, type MusicEvent } from './events.service';
import { eventStyles } from './events.styles';

interface NowPlayingProps {
  event: MusicEvent;
  isHost: boolean;
  onSuccess: () => void;
}

export function Now_playing({ event, isHost, onSuccess }: NowPlayingProps) {
  const { sourceKey, current, Play_event, Next } = usePlayer();

  const isPlayingHere = sourceKey === Event_key(event.id);
  const track = isPlayingHere ? current : event.current_track;

  // The server picks the most voted track, so every guest sees the same order.
  const advance: Advance = async (currentId) => {
    const updated = await Play_next_track(event.id, currentId);
    onSuccess();
    return updated.current_track;
  };

  // Errors while loading are shown by the player bar.
  const Start = () => Play_event(event.id, event.current_track, advance);

  return (
    <View style={eventStyles.card}>
      <Text style={eventStyles.title}>En cours</Text>
      {track ? (
        <View>
          <Text style={eventStyles.text}>{track.title}</Text>
          <Text style={eventStyles.muted}>{track.artist}</Text>
        </View>
      ) : (
        <Text style={eventStyles.muted}>Rien pour le moment</Text>
      )}
      {isHost && !isPlayingHere && (
        <Pressable style={eventStyles.button} onPress={Start}>
          <Text style={eventStyles.buttonText}>
            {event.current_track ? 'Reprendre la lecture ici' : 'Lancer la soirée'}
          </Text>
        </Pressable>
      )}
      {isHost && isPlayingHere && (
        <Pressable style={eventStyles.button} onPress={Next}>
          <Text style={eventStyles.buttonText}>Morceau suivant</Text>
        </Pressable>
      )}
    </View>
  );
}
