import { apiFetch } from './client';

export type Track = {
  id: string;
  title: string;
  artist: string;
  album: string | null;
  duration_ms: number;
};

export function Search_tracks(query: string): Promise<Track[]> {
  return apiFetch<Track[]>(`/tracks/search?q=${encodeURIComponent(query)}`);
}

export function Get_stream_url(trackId: string): Promise<{ url: string }> {
  return apiFetch<{ url: string }>(`/tracks/${encodeURIComponent(trackId)}/stream`);
}
