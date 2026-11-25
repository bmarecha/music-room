import React, { useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';

import { Choice_picker } from './Choice_picker';
import {
  Create_event,
  Error_message,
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
];

interface CreateEventFormProps {
  onSuccess: () => void;
}

export function Create_event_form({ onSuccess }: CreateEventFormProps) {
  const [title, setTitle] = useState('');
  const [visibility, setVisibility] = useState<'public' | 'private'>('public');
  const [license, setLicense] = useState<EventLicense>('everyone');
  const [error, setError] = useState<string | null>(null);

  function Reset_form() {
    setTitle('');
    setError(null);
  }

  async function Submit_event() {
    try {
      await Create_event({
        title: title.trim(),
        visibility,
        license_restriction: license,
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
