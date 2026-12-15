import { apiFetch, getApiAccessToken } from '@/api/client';
import { Get_api_url } from '@/api/config';
import type { Track } from '@/api/tracks';

export { Search_tracks, type Track } from '@/api/tracks';
export type Role = 'viewer' | 'editor';
export type Collaborator = { playlist_id: number; user_id: number; role: Role };

export type Playlist = {
  id: number;
  creator_id: number;
  title: string;
  visibility: 'public' | 'private';
  license_restriction: 'everyone_edit' | 'invited_only_edit';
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
  data: Partial<Pick<Playlist, 'title' | 'visibility' | 'license_restriction'>>,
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

export function Move_track(id: number, trackId: string, position: number): Promise<PlaylistTrack> {
  return apiFetch<PlaylistTrack>(`/playlists/${id}/tracks/${encodeURIComponent(trackId)}`, {
    method: 'PATCH',
    body: JSON.stringify({ position }),
  });
}

export function Get_collaborators(id: number): Promise<Collaborator[]> {
  return apiFetch<Collaborator[]>(`/playlists/${id}/collaborators`);
}

export function Set_collaborator(id: number, userId: number, role: Role): Promise<Collaborator> {
  return apiFetch<Collaborator>(`/playlists/${id}/collaborators`, {
    method: 'POST',
    body: JSON.stringify({ user_id: userId, role }),
  });
}
export function Remove_collaborator(id: number, userId: number): Promise<void> {
  return apiFetch<void>(`/playlists/${id}/collaborators/${userId}`, { method: 'DELETE' });
}

export function Watch_playlist(id: number, onChange: () => void): () => void {
  let socket: WebSocket | null = null;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let stopped = false;

  function Connect() {
    const ws = new WebSocket(`${Get_api_url().replace(/^http/, 'ws')}/playlists/${id}/ws`);
    socket = ws;
    ws.onopen = () => ws.send(JSON.stringify({ token: getApiAccessToken() }));
    ws.onmessage = () => onChange();
    ws.onclose = (event) => {
      // 1008 = accès refusé : inutile de réessayer.
      if (!stopped && event.code !== 1008) timer = setTimeout(Connect, 2000);
    };
  }

  Connect();
  return () => {
    stopped = true;
    clearTimeout(timer);
    socket?.close();
  };
}