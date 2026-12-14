import { useAudioPlayer, useAudioPlayerStatus } from 'expo-audio';
import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';

import { Get_stream_url, type Track } from '@/api/tracks';

// Returns the track to play after currentId, or null when there is nothing left.
export type Advance = (currentId: string | null) => Promise<Track | null>;

type Source =
  | { kind: 'playlist'; key: string; tracks: Track[] }
  | { kind: 'event'; key: string; advance: Advance };

// Unplayable tracks skipped in a row before giving up.
const MAX_SKIPS = 5;

export const Playlist_key = (id: number) => `playlist:${id}`;
export const Event_key = (id: number) => `event:${id}`;

type PlayerContextValue = {
  current: Track | null;
  sourceKey: string | null;
  isPlaying: boolean;
  error: string | null;
  Play_playlist: (playlistId: number, tracks: Track[], index: number) => void;
  Update_playlist_queue: (playlistId: number, tracks: Track[]) => void;
  Play_event: (eventId: number, first: Track | null, advance: Advance) => void;
  Toggle: () => void;
  Next: () => void;
  Stop: () => void;
};

const PlayerContext = createContext<PlayerContextValue | null>(null);

export function PlayerProvider({ children }: { children: React.ReactNode }) {
  const player = useAudioPlayer(null);
  const status = useAudioPlayerStatus(player);
  const [current, setCurrent] = useState<Track | null>(null);
  const [sourceKey, setSourceKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Refs, so that moving to the next track always sees the latest values.
  const source = useRef<Source | null>(null);
  const currentRef = useRef<Track | null>(null);
  const position = useRef(0);
  const request = useRef(0);

  const Show = (track: Track | null) => {
    currentRef.current = track;
    setCurrent(track);
  };

  // Each new choice cancels what an older one was still loading.
  const Start_request = useCallback(() => {
    player.pause();
    setError(null);
    return ++request.current;
  }, [player]);

  // true: playing, false: cannot be played, null: another track was chosen meanwhile.
  const Try_play = useCallback(
    async (track: Track, myRequest: number): Promise<boolean | null> => {
      Show(track);
      try {
        const { url } = await Get_stream_url(track.id);
        if (myRequest !== request.current) return null;
        player.replace(url);
        player.play();
        return true;
      } catch (err) {
        console.error('[PlayerProvider] cannot play track:', err);
        if (myRequest !== request.current) return null;
        setError(`Impossible de lire « ${track.title} ».`);
        return false;
      }
    },
    [player],
  );

  const Play_playlist_from = useCallback(
    async (tracks: Track[], index: number) => {
      const myRequest = Start_request();
      for (let i = index; i < tracks.length; i++) {
        position.current = i;
        if ((await Try_play(tracks[i], myRequest)) !== false) return;
      }
    },
    [Start_request, Try_play],
  );

  const Play_event_from = useCallback(
    async (advance: Advance, currentId: string | null, first: Track | null) => {
      const myRequest = Start_request();
      let track = first;
      let lastId = currentId;
      for (let attempt = 0; attempt < MAX_SKIPS; attempt++) {
        if (!track) {
          try {
            track = await advance(lastId);
          } catch (err) {
            console.error('[PlayerProvider] cannot get next event track:', err);
            if (myRequest === request.current) setError('Impossible de passer au morceau suivant.');
            return;
          }
          if (myRequest !== request.current) return;
          if (!track) {
            Show(null);
            return;
          }
        }
        if ((await Try_play(track, myRequest)) !== false) return;
        lastId = track.id;
        track = null;
      }
    },
    [Start_request, Try_play],
  );

  const Next = useCallback(() => {
    const active = source.current;
    if (!active) return;
    if (active.kind === 'event') {
      Play_event_from(active.advance, currentRef.current?.id ?? null, null);
      return;
    }
    const index = active.tracks.findIndex((track) => track.id === currentRef.current?.id);
    // If the current track was removed, the following one took its place.
    const nextIndex = index === -1 ? position.current : index + 1;
    if (nextIndex < active.tracks.length) Play_playlist_from(active.tracks, nextIndex);
  }, [Play_event_from, Play_playlist_from]);

  useEffect(() => {
    if (status.didJustFinish) Next();
  }, [status.didJustFinish, Next]);

  const Use_source = (next: Source) => {
    source.current = next;
    setSourceKey(next.key);
  };

  const Play_playlist = useCallback(
    (playlistId: number, tracks: Track[], index: number) => {
      Use_source({ kind: 'playlist', key: Playlist_key(playlistId), tracks });
      Play_playlist_from(tracks, index);
    },
    [Play_playlist_from],
  );

  const Update_playlist_queue = useCallback((playlistId: number, tracks: Track[]) => {
    const active = source.current;
    if (active?.kind === 'playlist' && active.key === Playlist_key(playlistId)) {
      source.current = { ...active, tracks };
    }
  }, []);

  const Play_event = useCallback(
    (eventId: number, first: Track | null, advance: Advance) => {
      Use_source({ kind: 'event', key: Event_key(eventId), advance });
      Play_event_from(advance, null, first);
    },
    [Play_event_from],
  );

  const Toggle = () => {
    if (status.playing) {
      player.pause();
      return;
    }
    if (status.didJustFinish) player.seekTo(0);
    player.play();
  };

  const Stop = () => {
    request.current++;
    player.pause();
    source.current = null;
    Show(null);
    setSourceKey(null);
    setError(null);
  };

  return (
    <PlayerContext.Provider
      value={{
        current,
        sourceKey,
        isPlaying: status.playing,
        error,
        Play_playlist,
        Update_playlist_queue,
        Play_event,
        Toggle,
        Next,
        Stop,
      }}
    >
      {children}
    </PlayerContext.Provider>
  );
}

export function usePlayer(): PlayerContextValue {
  const context = useContext(PlayerContext);
  if (!context) throw new Error('usePlayer must be used inside PlayerProvider');
  return context;
}
