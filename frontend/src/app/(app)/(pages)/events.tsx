import React, { useCallback, useEffect, useState } from 'react';
import { SafeAreaView, ScrollView, Text } from 'react-native';

import { Create_event_form } from '@/components/events/Create_event_form';
import { Event_list } from '@/components/events/Event_list';
import { Error_message, Get_events, type MusicEvent } from '@/components/events/events.service';
import { eventStyles } from '@/components/events/events.styles';

export default function Events_screen() {
  const [events, setEvents] = useState<MusicEvent[]>([]);
  const [error, setError] = useState<string | null>(null);

  const Load_events = useCallback(async () => {
    try {
      setEvents(await Get_events());
    } catch (err) {
      console.error('[Events_screen] load failed:', err);
      setError(Error_message(err));
    }
  }, []);

  useEffect(() => {
    Load_events();
  }, [Load_events]);

  return (
    <SafeAreaView style={eventStyles.screen}>
      <ScrollView contentContainerStyle={eventStyles.container}>
        {error && <Text style={eventStyles.error}>{error}</Text>}
        <Create_event_form onSuccess={Load_events} />
        <Event_list events={events} />
      </ScrollView>
    </SafeAreaView>
  );
}
