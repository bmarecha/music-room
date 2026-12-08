import { apiFetch } from '@/api/client';
import type { Track } from '@/api/tracks';

export { Search_tracks, type Track } from '@/api/tracks';

export type Playlist = {
  id: number;
  creator_id: number;
  title: string;
  visibility: 'public' | 'private';
};

export type PlaylistTrack = { track_id: string; position: number; track: Track };

export function Get_playlists(): Promise<Playlist[]> {
  return apiFetch<Playlist[]>('/playlists');
}

export function Create_playlist(title: string): Promise<Playlist> {
  return apiFetch<Playlist>('/playlists', { method: 'POST', body: JSON.stringify({ title }) });
}

export function Update_playlist(
  id: number,
  data: Partial<Pick<Playlist, 'title' | 'visibility'>>,
): Promise<Playlist> {
  return apiFetch<Playlist>(`/playlists/${id}`, { method: 'PATCH', body: JSON.stringify(data) });
}

export function Delete_playlist(id: number): Promise<void> {
  return apiFetch<void>(`/playlists/${id}`, { method: 'DELETE' });
}

export function Get_playlist_tracks(id: number): Promise<PlaylistTrack[]> {
  return apiFetch<PlaylistTrack[]>(`/playlists/${id}/tracks`);
}

export function Add_track(id: number, track: Track): Promise<PlaylistTrack> {
  const body = JSON.stringify({ track_id: track.id, track });
  return apiFetch<PlaylistTrack>(`/playlists/${id}/tracks`, { method: 'POST', body });
}

export function Remove_track(id: number, trackId: string): Promise<void> {
  return apiFetch<void>(`/playlists/${id}/tracks/${encodeURIComponent(trackId)}`, {
    method: 'DELETE',
  });
}

export function Error_message(error: unknown): string {
  return error instanceof Error ? error.message : 'Une erreur est survenue.';
}
