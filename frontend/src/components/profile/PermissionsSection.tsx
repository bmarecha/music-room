import React, { useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';
import { profileService, type Permissions } from './profile.service';

interface PermissionsSectionProps {
  permissions: Permissions;
  onSuccess: () => void;
}

const roleLabel: Record<string, string> = {
  owner: 'Propriétaire',
  editor: 'Éditeur',
  viewer: 'Lecteur',
  host: 'Hôte',
  guest: 'Invité',
};

const voteRuleLabel: Record<string, string> = {
  everyone: 'Tout le monde vote',
  invited_only: 'Invités uniquement',
  location_time_restricted: 'Vote sur place, aux horaires',
};

const editRuleLabel: Record<string, string> = {
  everyone_edit: 'Tout le monde modifie',
  invited_only_edit: 'Invités uniquement',
};

export function PermissionsSection({ permissions, onSuccess }: PermissionsSectionProps) {
  const [leavingId, setLeavingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleLeavePlaylist = async (playlistId: number) => {
    setLeavingId(playlistId);
    setError(null);
    try {
      await profileService.leavePlaylist(playlistId);
      onSuccess();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Impossible de quitter la playlist');
    } finally {
      setLeavingId(null);
    }
  };

  return (
    <View style={styles.card}>
      <Text style={styles.title}>Mes permissions</Text>
      {error && <Text style={styles.errorText}>{error}</Text>}

      <Text style={styles.subtitle}>Playlists ({permissions.playlists.length})</Text>
      {permissions.playlists.length === 0 && (
        <Text style={styles.emptyText}>Aucune playlist</Text>
      )}
      {permissions.playlists.map((playlist) => (
        <View key={`p-${playlist.id}`} style={styles.row}>
          <Pressable style={styles.infoCol} onPress={() => router.push('/playlists')}>
            <Text style={styles.name}>{playlist.title}</Text>
            <Text style={styles.details}>
              {playlist.visibility === 'public' ? 'Publique' : 'Privée'} ·{' '}
              {editRuleLabel[playlist.edit_rule]} ·{' '}
              {playlist.can_edit ? 'tu peux modifier' : 'lecture seule'}
            </Text>
          </Pressable>
          <View style={styles.badge}>
            <Text style={styles.badgeText}>{roleLabel[playlist.role]}</Text>
          </View>
          {playlist.role !== 'owner' &&
            (leavingId === playlist.id ? (
              <ActivityIndicator color="#6C47FF" />
            ) : (
              <Pressable style={styles.leaveBtn} onPress={() => handleLeavePlaylist(playlist.id)}>
                <Text style={styles.leaveBtnText}>Quitter</Text>
              </Pressable>
            ))}
        </View>
      ))}

      <Text style={styles.subtitle}>Events ({permissions.events.length})</Text>
      {permissions.events.length === 0 && <Text style={styles.emptyText}>Aucun event</Text>}
      {permissions.events.map((event) => (
        <Pressable
          key={`e-${event.id}`}
          style={styles.row}
          onPress={() =>
            router.push({ pathname: '/event', params: { eventId: String(event.id) } })
          }
        >
          <View style={styles.infoCol}>
            <Text style={styles.name}>{event.title}</Text>
            <Text style={styles.details}>
              {event.visibility === 'public' ? 'Public' : 'Privé'} · {voteRuleLabel[event.vote_rule]}
              {event.invitation_status ? ` · invitation ${event.invitation_status}` : ''}
            </Text>
          </View>
          <View style={styles.badge}>
            <Text style={styles.badgeText}>{roleLabel[event.role]}</Text>
          </View>
        </Pressable>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: '#fff',
    padding: 16,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: '#eee',
    gap: 10,
    marginBottom: 12,
  },
  title: { fontSize: 15, fontWeight: '700', color: '#111' },
  subtitle: { fontSize: 13, fontWeight: '600', color: '#555', marginTop: 4 },
  errorText: { color: '#ff4d4f', fontSize: 13 },
  emptyText: { color: '#888', fontStyle: 'italic', fontSize: 13 },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingVertical: 6,
    borderTopWidth: 1,
    borderTopColor: '#f0f0f0',
  },
  infoCol: { flex: 1, gap: 2 },
  name: { fontSize: 14, fontWeight: '600', color: '#111' },
  details: { fontSize: 12, color: '#888' },
  badge: { backgroundColor: '#f2f0ff', paddingHorizontal: 8, paddingVertical: 3, borderRadius: 6 },
  badgeText: { color: '#6C47FF', fontSize: 11, fontWeight: '600' },
  leaveBtn: { paddingHorizontal: 8, paddingVertical: 4, borderRadius: 8, borderWidth: 1, borderColor: '#ff4d4f' },
  leaveBtnText: { color: '#ff4d4f', fontSize: 12, fontWeight: '600' },
});