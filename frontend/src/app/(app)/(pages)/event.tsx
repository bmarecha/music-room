import React, { useCallback, useEffect, useState } from 'react';
import { SafeAreaView, ScrollView, Text } from 'react-native';
import { Stack, useLocalSearchParams } from 'expo-router';

import { Invite_friends } from '@/components/events/Invite_friends';
import { Now_playing } from '@/components/events/Now_playing';
import { Suggest_track_form } from '@/components/events/Suggest_track_form';
import { Track_ranking } from '@/components/events/Track_ranking';
import {
  Error_message,
  Get_event,
  Get_invitations,
  Get_ranking,
  type EventInvitation,
  type MusicEvent,
  type TrackScore,
} from '@/components/events/events.service';
import { eventStyles } from '@/components/events/events.styles';
import { profileService, type Friend } from '@/components/profile/profile.service';
import { useAuth } from '@/context/AuthContext';

const REFRESH_DELAY_MS = 5000;

export default function Event_screen() {
  const { user } = useAuth();
  const eventId = Number(useLocalSearchParams<{ eventId: string }>().eventId);
  const [event, setEvent] = useState<MusicEvent | null>(null);
  const [ranking, setRanking] = useState<TrackScore[]>([]);
  const [invitations, setInvitations] = useState<EventInvitation[]>([]);
  const [friends, setFriends] = useState<Friend[]>([]);
  const [error, setError] = useState<string | null>(null);

  const Load_event = useCallback(async () => {
    try {
      const [eventData, rankingData, invitationData, friendData] = await Promise.all([
        Get_event(eventId),
        Get_ranking(eventId),
        Get_invitations(eventId),
        profileService.getMyFriends(),
      ]);
      setEvent(eventData);
      setRanking(rankingData);
      setInvitations(invitationData);
      setFriends(friendData);
    } catch (err) {
      console.error('[Event_screen] load failed:', err);
      setError(Error_message(err));
    }
  }, [eventId]);

  useEffect(() => {
    Load_event();
    const timer = setInterval(Load_event, REFRESH_DELAY_MS);
    return () => clearInterval(timer);
  }, [Load_event]);

  if (!event) {
    return <Text style={eventStyles.error}>{error}</Text>;
  }

  return (
    <SafeAreaView style={eventStyles.screen}>
      <Stack.Screen options={{ title: event.title }} />
      <ScrollView contentContainerStyle={eventStyles.container}>
        {error && <Text style={eventStyles.error}>{error}</Text>}
        <Now_playing event={event} isHost={event.host_id === user?.id} onSuccess={Load_event} />
        <Track_ranking event={event} ranking={ranking} onSuccess={Load_event} />
        <Suggest_track_form event={event} onSuccess={Load_event} />
        {event.host_id === user?.id && (
          <Invite_friends
            eventId={event.id}
            friends={friends}
            invitations={invitations}
            onSuccess={Load_event}
          />
        )}
      </ScrollView>
    </SafeAreaView>
  );
}
