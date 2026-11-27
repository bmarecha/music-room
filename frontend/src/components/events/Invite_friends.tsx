import React, { useState } from 'react';
import { Pressable, Text, View } from 'react-native';

import { Error_message, Invite_user, type EventInvitation } from './events.service';
import { eventStyles } from './events.styles';

type Friend = { id: number; public_name: string };

interface InviteFriendsProps {
  eventId: number;
  friends: Friend[];
  invitations: EventInvitation[];
  onSuccess: () => void;
}

export function Invite_friends({ eventId, friends, invitations, onSuccess }: InviteFriendsProps) {
  const [error, setError] = useState<string | null>(null);

  function Is_already_invited(friendId: number): boolean {
    return invitations.some((invitation) => invitation.user_id === friendId);
  }

  async function Invite(friendId: number) {
    try {
      await Invite_user(eventId, friendId);
      onSuccess();
    } catch (err) {
      console.error('[Invite_friends] invite failed:', err);
      setError(Error_message(err));
    }
  }

  return (
    <View style={eventStyles.card}>
      <Text style={eventStyles.title}>Inviter des amis</Text>
      {friends.length === 0 && <Text style={eventStyles.muted}>Aucun ami à inviter</Text>}
      {error && <Text style={eventStyles.error}>{error}</Text>}
      {friends.map((friend) => (
        <View key={friend.id} style={eventStyles.row}>
          <Text style={[eventStyles.text, eventStyles.grow]}>{friend.public_name}</Text>
          {Is_already_invited(friend.id) && <Text style={eventStyles.muted}>Invité</Text>}
          {!Is_already_invited(friend.id) && (
            <Pressable style={eventStyles.button} onPress={() => Invite(friend.id)}>
              <Text style={eventStyles.buttonText}>Inviter</Text>
            </Pressable>
          )}
        </View>
      ))}
    </View>
  );
}
