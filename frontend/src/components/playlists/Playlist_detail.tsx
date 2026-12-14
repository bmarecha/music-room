import React, { useCallback, useEffect, useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';

import { Playlist_key, usePlayer } from '@/context/PlayerContext';

import { Add_track_form } from './Add_track_form';
import {
  Delete_playlist,
  Error_message,
  Get_playlist_tracks,
  Move_track,
  Remove_track,
  Update_playlist,
  type Playlist,
  type PlaylistTrack,
} from './playlists.service';
import { playlistStyles as styles } from './playlists.styles';

interface PlaylistDetailProps {
  playlist: Playlist;
  isOwner: boolean;
  onSuccess: () => void;
}

export function Playlist_detail({ playlist, isOwner, onSuccess }: PlaylistDetailProps) {
  const { current, sourceKey, Play_playlist, Update_playlist_queue } = usePlayer();
  const [items, setItems] = useState<PlaylistTrack[]>([]);
  const [title, setTitle] = useState(playlist.title);
  const [error, setError] = useState<string | null>(null);

  const Load_tracks = useCallback(async () => {
    try {
      const loaded = await Get_playlist_tracks(playlist.id);
      setItems(loaded);
      Update_playlist_queue(
        playlist.id,
        loaded.map((item) => item.track),
      );
    } catch (err) {
      console.error('[Playlist_detail] load failed:', err);
      setError(Error_message(err));
    }
  }, [playlist.id, Update_playlist_queue]);

  useEffect(() => {
    Load_tracks();
  }, [Load_tracks]);

  async function Run(action: () => Promise<unknown>, after: () => void) {
    try {
      setError(null);
      await action();
      after();
    } catch (err) {
      console.error('[Playlist_detail] action failed:', err);
      setError(Error_message(err));
    }
  }

  const tracks = items.map((item) => item.track);
  const canRename = title.trim() !== '' && title.trim() !== playlist.title;

  return (
    <View>
      {error && <Text style={styles.error}>{error}</Text>}

      {isOwner && (
        <View style={styles.card}>
          <View style={styles.row}>
            <TextInput
              style={[styles.input, styles.grow]}
              value={title}
              onChangeText={setTitle}
              placeholder="Nom de la playlist"
              placeholderTextColor="#aaa"
            />
            <Pressable
              style={[styles.button, !canRename && styles.disabled]}
              disabled={!canRename}
              onPress={() =>
                Run(() => Update_playlist(playlist.id, { title: title.trim() }), onSuccess)
              }
            >
              <Text style={styles.buttonText}>Renommer</Text>
            </Pressable>
          </View>
          <Pressable
            style={styles.outlineButton}
            onPress={() =>
              Run(
                () =>
                  Update_playlist(playlist.id, {
                    visibility: playlist.visibility === 'public' ? 'private' : 'public',
                  }),
                onSuccess,
              )
            }
          >
            <Text style={styles.outlineText}>
              Rendre {playlist.visibility === 'public' ? 'privée' : 'publique'}
            </Text>
          </Pressable>
          <Pressable
            style={styles.outlineButton}
            onPress={() =>
              Run(
                () =>
                  Update_playlist(playlist.id, {
                    license_restriction:
                      playlist.license_restriction === 'everyone_edit'
                        ? 'invited_only_edit'
                        : 'everyone_edit',
                  }),
                onSuccess,
              )
            }
          >
            <Text style={styles.outlineText}>
              {playlist.license_restriction === 'everyone_edit'
                ? 'Réserver la modification aux invités'
                : 'Autoriser tout le monde à modifier'}
            </Text>
          </Pressable>
        </View>
      )}

      <View style={styles.card}>
        <Text style={styles.title}>Titres</Text>
        {items.length === 0 && <Text style={styles.muted}>Aucun titre</Text>}
        {items.map((item, index) => {
          const isCurrent =
            sourceKey === Playlist_key(playlist.id) && current?.id === item.track_id;
          return (
            <View key={item.track_id} style={styles.row}>
              <Pressable
                style={[styles.row, styles.grow]}
                onPress={() => Play_playlist(playlist.id, tracks, index)}
              >
                <Text style={[styles.muted, isCurrent && styles.playing]}>
                  {isCurrent ? '▶' : index + 1}
                </Text>
                <View style={styles.grow}>
                  <Text style={[styles.text, isCurrent && styles.playing]}>{item.track.title}</Text>
                  <Text style={styles.muted}>{item.track.artist}</Text>
                </View>
              </Pressable>
              <Pressable
                style={[styles.outlineButton, index === 0 && styles.disabled]}
                disabled={index === 0}
                onPress={() =>
                  Run(() => Move_track(playlist.id, item.track_id, index - 1), Load_tracks)
                }
              >
                <Text style={styles.outlineText}>↑</Text>
              </Pressable>
              <Pressable
                style={[styles.outlineButton, index === items.length - 1 && styles.disabled]}
                disabled={index === items.length - 1}
                onPress={() =>
                  Run(() => Move_track(playlist.id, item.track_id, index + 1), Load_tracks)
                }
              >
                <Text style={styles.outlineText}>↓</Text>
              </Pressable>
              <Pressable
                onPress={() => Run(() => Remove_track(playlist.id, item.track_id), Load_tracks)}
              >
                <Text style={styles.danger}>Retirer</Text>
              </Pressable>
            </View>
          );
        })}
      </View>

      <Add_track_form
        playlistId={playlist.id}
        addedIds={items.map((item) => item.track_id)}
        onSuccess={Load_tracks}
      />

      {isOwner && (
        <Pressable
          style={styles.outlineButton}
          onPress={() => Run(() => Delete_playlist(playlist.id), onSuccess)}
        >
          <Text style={styles.danger}>Supprimer la playlist</Text>
        </Pressable>
      )}
    </View>
  );
}
