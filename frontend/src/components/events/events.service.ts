import * as Location from 'expo-location';

import { Get_api_url } from '@/api/config';
import { apiFetch, getApiAccessToken } from '@/api/client';
import type { Track } from '@/api/tracks';

export { Search_tracks, type Track } from '@/api/tracks';

export type EventLicense = 'everyone' | 'invited_only' | 'location_time_restricted';

export type MusicEvent = {
  id: number;
  host_id: number;
  title: string;
  visibility: 'public' | 'private';
  license_restriction: EventLicense;
  latitude: number | null;
  longitude: number | null;
  geo_radius_meters: number | null;
  start_time: string | null;
  end_time: string | null;
  current_track: Track | null;
};

export type EventCreate = Partial<Omit<MusicEvent, 'id' | 'host_id' | 'current_track'>> & {
  title: string;
};

export type TrackScore = { track: Track; score: number; my_vote: number };

export type Position = { latitude: number; longitude: number };

export type EventInvitation = { event_id: number; user_id: number; status: string };

export function Get_events(): Promise<MusicEvent[]> {
  return apiFetch<MusicEvent[]>('/events');
}

export function Get_event(eventId: number): Promise<MusicEvent> {
  return apiFetch<MusicEvent>(`/events/${eventId}`);
}

export function Create_event(data: EventCreate): Promise<MusicEvent> {
  return apiFetch<MusicEvent>('/events', { method: 'POST', body: JSON.stringify(data) });
}

export function Get_ranking(eventId: number): Promise<TrackScore[]> {
  return apiFetch<TrackScore[]>(`/events/${eventId}/tracks`);
}

// Only moves on if currentTrackId is still the current track, so a double call skips one track.
export function Play_next_track(
  eventId: number,
  currentTrackId: string | null,
): Promise<MusicEvent> {
  const body = JSON.stringify({ current_track_id: currentTrackId });
  return apiFetch<MusicEvent>(`/events/${eventId}/next`, { method: 'POST', body });
}

export function Get_invitations(eventId: number): Promise<EventInvitation[]> {
  return apiFetch<EventInvitation[]>(`/events/${eventId}/invitations`);
}

export function Invite_user(eventId: number, userId: number): Promise<EventInvitation> {
  const body = JSON.stringify({ user_id: userId });
  return apiFetch<EventInvitation>(`/events/${eventId}/invitations`, { method: 'POST', body });
}

export async function Get_current_position(): Promise<Position> {
  const permission = await Location.requestForegroundPermissionsAsync();
  if (!permission.granted) {
    throw new Error('Autorisez la localisation pour continuer.');
  }
  const location = await Location.getCurrentPositionAsync();
  return { latitude: location.coords.latitude, longitude: location.coords.longitude };
}

async function Get_position_if_required(event: MusicEvent): Promise<Partial<Position>> {
  if (event.license_restriction !== 'location_time_restricted') {
    return {};
  }
  return Get_current_position();
}

export async function Vote_for_track(event: MusicEvent, track: Track, value: number) {
  const position = await Get_position_if_required(event);
  const body = JSON.stringify({ track_id: track.id, track, vote_value: value, ...position });
  return apiFetch(`/events/${event.id}/votes`, { method: 'POST', body });
}

export function Error_message(error: unknown): string {
  if (error instanceof Error) {
    return error.message;
  }
  return 'Une erreur est survenue.';
}

export function Watch_event(id: number, onChange: () => void): () => void {
  let socket: WebSocket | null = null;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let stopped = false;

  function Connect() {
    const ws = new WebSocket(`${Get_api_url().replace(/^http/, 'ws')}/events/${id}/ws`);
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