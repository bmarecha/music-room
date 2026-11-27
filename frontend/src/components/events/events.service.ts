import * as Location from 'expo-location';

import { apiFetch } from '@/api/client';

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
};

export type EventCreate = Partial<Omit<MusicEvent, 'id' | 'host_id'>> & { title: string };

export type Track = {
  id: string;
  title: string;
  artist: string;
  album: string | null;
  duration_ms: number;
};

export type TrackScore = { track: Track; score: number };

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

export function Get_invitations(eventId: number): Promise<EventInvitation[]> {
  return apiFetch<EventInvitation[]>(`/events/${eventId}/invitations`);
}

export function Invite_user(eventId: number, userId: number): Promise<EventInvitation> {
  const body = JSON.stringify({ user_id: userId });
  return apiFetch<EventInvitation>(`/events/${eventId}/invitations`, { method: 'POST', body });
}

export function Search_tracks(query: string): Promise<Track[]> {
  return apiFetch<Track[]>(`/tracks/search?q=${encodeURIComponent(query)}`);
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
