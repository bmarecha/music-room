import { useAudioPlayer, useAudioPlayerStatus } from 'expo-audio';
import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';

import { Get_stream_url, type Track } from '@/api/tracks';

type Queue = { id: number; tracks: Track[] };

type PlayerContextValue = {
  current: Track | null;
  queueId: number | null;
  isPlaying: boolean;
  error: string | null;
  Play: (queueId: number, tracks: Track[], index: number) => void;
  Update_queue: (queueId: number, tracks: Track[]) => void;
  Toggle: () => void;
  Next: () => void;
  Stop: () => void;
};

const PlayerContext = createContext<PlayerContextValue | null>(null);

export function PlayerProvider({ children }: { children: React.ReactNode }) {
  const player = useAudioPlayer(null);
  const status = useAudioPlayerStatus(player);
  const [current, setCurrent] = useState<Track | null>(null);
  const [queueId, setQueueId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Refs, so that moving to the next track always sees the latest queue.
  const queue = useRef<Queue>({ id: 0, tracks: [] });
  const position = useRef(0);
  const request = useRef(0);

  // Plays the track at this index, or the first one after it that can be loaded.
  const Play_from = useCallback(
    async (index: number) => {
      const myRequest = ++request.current;
      player.pause();
      setError(null);
      for (let i = index; i < queue.current.tracks.length; i++) {
        const track = queue.current.tracks[i];
        position.current = i;
        setCurrent(track);
        try {
          const { url } = await Get_stream_url(track.id);
          // Another track was chosen while this one was loading.
          if (myRequest !== request.current) return;
          player.replace(url);
          player.play();
          return;
        } catch (err) {
          console.error('[PlayerProvider] cannot play track:', err);
          if (myRequest !== request.current) return;
          setError(`Impossible de lire « ${track.title} ».`);
        }
      }
    },
    [player],
  );

  const Next = useCallback(() => {
    const index = queue.current.tracks.findIndex((track) => track.id === current?.id);
    // If the current track was removed, the following one took its place.
    const nextIndex = index === -1 ? position.current : index + 1;
    if (nextIndex < queue.current.tracks.length) Play_from(nextIndex);
  }, [current, Play_from]);

  const nextRef = useRef(Next);
  useEffect(() => {
    nextRef.current = Next;
  }, [Next]);

  useEffect(() => {
    if (status.didJustFinish) nextRef.current();
  }, [status.didJustFinish]);

  const Play = useCallback(
    (id: number, tracks: Track[], index: number) => {
      queue.current = { id, tracks };
      setQueueId(id);
      Play_from(index);
    },
    [Play_from],
  );

  const Update_queue = useCallback((id: number, tracks: Track[]) => {
    if (queue.current.id === id) queue.current = { id, tracks };
  }, []);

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
    setCurrent(null);
    setQueueId(null);
    setError(null);
  };

  return (
    <PlayerContext.Provider
      value={{
        current,
        queueId,
        isPlaying: status.playing,
        error,
        Play,
        Update_queue,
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
