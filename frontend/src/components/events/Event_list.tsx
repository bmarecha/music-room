import React from 'react';
import { Pressable, Text, View } from 'react-native';
import { router } from 'expo-router';

import type { EventLicense, MusicEvent } from './events.service';
import { eventStyles } from './events.styles';

const LICENSE_LABELS: Record<EventLicense, string> = {
  everyone: 'Tout le monde vote',
  invited_only: 'Seuls les invités votent',
  location_time_restricted: 'Vote sur place',
};

interface EventListProps {
  events: MusicEvent[];
}

function Open_event(eventId: number) {
  router.push({ pathname: '/event', params: { eventId: String(eventId) } });
}

export function Event_list({ events }: EventListProps) {
  return (
    <View style={eventStyles.card}>
      <Text style={eventStyles.title}>Événements ({events.length})</Text>
      {events.length === 0 && <Text style={eventStyles.muted}>Aucun événement pour le moment</Text>}
      {events.map((event) => (
        <Pressable key={event.id} onPress={() => Open_event(event.id)}>
          <Text style={eventStyles.text}>{event.title}</Text>
          <Text style={eventStyles.muted}>
            {event.visibility === 'private' && 'Privé · '}
            {LICENSE_LABELS[event.license_restriction]}
          </Text>
        </Pressable>
      ))}
    </View>
  );
}
