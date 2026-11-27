import React, { useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';

import { Choice_picker } from './Choice_picker';
import {
  Create_event,
  Error_message,
  Get_current_position,
  type EventCreate,
  type EventLicense,
} from './events.service';
import { eventStyles } from './events.styles';

const VISIBILITIES = [
  { value: 'public' as const, label: 'Public' },
  { value: 'private' as const, label: 'Privé' },
];

const LICENSES = [
  { value: 'everyone' as const, label: 'Tout le monde' },
  { value: 'invited_only' as const, label: 'Invités' },
  { value: 'location_time_restricted' as const, label: 'Sur place' },
];

interface CreateEventFormProps {
  onSuccess: () => void;
}

function Read_date(text: string): string {
  const date = new Date(text.trim().replace(' ', 'T'));
  if (Number.isNaN(date.getTime())) {
    throw new Error('Date invalide, format attendu : AAAA-MM-JJ HH:MM');
  }
  return date.toISOString();
}

export function Create_event_form({ onSuccess }: CreateEventFormProps) {
  const [title, setTitle] = useState('');
  const [visibility, setVisibility] = useState<'public' | 'private'>('public');
  const [license, setLicense] = useState<EventLicense>('everyone');
  const [radius, setRadius] = useState('200');
  const [start, setStart] = useState('');
  const [end, setEnd] = useState('');
  const [error, setError] = useState<string | null>(null);

  async function Build_place_rules(): Promise<Partial<EventCreate>> {
    if (license !== 'location_time_restricted') {
      return {};
    }
    const position = await Get_current_position();
    return {
      ...position,
      geo_radius_meters: Number(radius),
      start_time: Read_date(start),
      end_time: Read_date(end),
    };
  }

  function Reset_form() {
    setTitle('');
    setStart('');
    setEnd('');
    setError(null);
  }

  async function Submit_event() {
    try {
      const rules = await Build_place_rules();
      await Create_event({
        title: title.trim(),
        visibility,
        license_restriction: license,
        ...rules,
      });
      Reset_form();
      onSuccess();
    } catch (err) {
      console.error('[Create_event_form] create failed:', err);
      setError(Error_message(err));
    }
  }

  return (
    <View style={eventStyles.card}>
      <Text style={eventStyles.title}>Nouvel événement</Text>
      <TextInput
        style={eventStyles.input}
        value={title}
        onChangeText={setTitle}
        placeholder="Nom de l'événement"
      />
      <Choice_picker choices={VISIBILITIES} value={visibility} onChange={setVisibility} />
      <Text style={eventStyles.muted}>Qui peut voter ?</Text>
      <Choice_picker choices={LICENSES} value={license} onChange={setLicense} />
      {license === 'location_time_restricted' && (
        <View style={eventStyles.card}>
          <Text style={eventStyles.muted}>Le lieu est votre position actuelle.</Text>
          <TextInput
            style={eventStyles.input}
            value={radius}
            onChangeText={setRadius}
            keyboardType="numeric"
            placeholder="Rayon en mètres"
          />
          <TextInput
            style={eventStyles.input}
            value={start}
            onChangeText={setStart}
            placeholder="Début : AAAA-MM-JJ HH:MM"
          />
          <TextInput
            style={eventStyles.input}
            value={end}
            onChangeText={setEnd}
            placeholder="Fin : AAAA-MM-JJ HH:MM"
          />
        </View>
      )}
      {error && <Text style={eventStyles.error}>{error}</Text>}
      <Pressable
        style={[eventStyles.button, !title.trim() && eventStyles.disabled]}
        onPress={Submit_event}
        disabled={!title.trim()}
      >
        <Text style={eventStyles.buttonText}>Créer</Text>
      </Pressable>
    </View>
  );
}
