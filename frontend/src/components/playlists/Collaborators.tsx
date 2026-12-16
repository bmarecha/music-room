import React, { useEffect, useState } from 'react';
import { Pressable, Text, View } from 'react-native';

import { Get_my_friends, type Friend } from '@/components/profile/profile.service';

import {
  Error_message,
  Remove_collaborator,
  Set_collaborator,
  type Collaborator,
  type Role,
} from './playlists.service';
import { playlistStyles as styles } from './playlists.styles';

interface CollaboratorsProps {
  playlistId: number;
  collaborators: Collaborator[];
  onSuccess: () => void;
}

const ROLE_LABELS: Record<Role, string> = { editor: 'Éditeur', viewer: 'Lecteur' };

export function Collaborators({ playlistId, collaborators, onSuccess }: CollaboratorsProps) {
  const [friends, setFriends] = useState<Friend[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Get_my_friends()
      .then(setFriends)
      .catch((err) => {
        console.error('[Collaborators] load friends failed:', err);
        setError(Error_message(err));
      });
  }, []);

  async function Run(action: () => Promise<unknown>) {
    try {
      setError(null);
      await action();
      onSuccess();
    } catch (err) {
      console.error('[Collaborators] action failed:', err);
      setError(Error_message(err));
    }
  }

  function Name_of(userId: number): string {
    return friends.find((friend) => friend.id === userId)?.public_name ?? `Utilisateur #${userId}`;
  }

  const invitable = friends.filter(
    (friend) => !collaborators.some((collaborator) => collaborator.user_id === friend.id),
  );

  return (
    <View style={styles.card}>
      <Text style={styles.title}>Collaborateurs</Text>
      {error && <Text style={styles.error}>{error}</Text>}
      {collaborators.length === 0 && <Text style={styles.muted}>Aucun collaborateur</Text>}

      {collaborators.map(({ user_id, role }) => {
        const otherRole: Role = role === 'editor' ? 'viewer' : 'editor';
        return (
          <View key={user_id} style={styles.row}>
            <View style={styles.grow}>
              <Text style={styles.text}>{Name_of(user_id)}</Text>
              <Text style={styles.muted}>{ROLE_LABELS[role]}</Text>
            </View>
            <Pressable
              style={styles.outlineButton}
              onPress={() => Run(() => Set_collaborator(playlistId, user_id, otherRole))}
            >
              <Text style={styles.outlineText}>Passer en {ROLE_LABELS[otherRole]}</Text>
            </Pressable>
            <Pressable onPress={() => Run(() => Remove_collaborator(playlistId, user_id))}>
              <Text style={styles.danger}>Retirer</Text>
            </Pressable>
          </View>
        );
      })}

      <Text style={styles.title}>Inviter un ami</Text>
      {invitable.length === 0 && <Text style={styles.muted}>Aucun ami à inviter</Text>}
      {invitable.map((friend) => (
        <View key={friend.id} style={styles.row}>
          <Text style={[styles.text, styles.grow]}>{friend.public_name}</Text>
          {(['editor', 'viewer'] as const).map((role) => (
            <Pressable
              key={role}
              style={styles.outlineButton}
              onPress={() => Run(() => Set_collaborator(playlistId, friend.id, role))}
            >
              <Text style={styles.outlineText}>{ROLE_LABELS[role]}</Text>
            </Pressable>
          ))}
        </View>
      ))}
    </View>
  );
}