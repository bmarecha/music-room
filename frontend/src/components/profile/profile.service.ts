import { apiFetch } from '@/api/client';

export type VisibilityLevel = 'public' | 'friends' | 'private';
export type PreferenceType = 'genre' | 'artist';

export type MusicPreference = {
  preference_type: PreferenceType;
  preference_value: string;
};

export type Profile = {
  id: number;
  public_name: string;
  bio: string | null;
  birthdate: string | null;
  bio_visibility: VisibilityLevel;
  birthdate_visibility: VisibilityLevel;
  music_preferences_visibility: VisibilityLevel;
  friends_visibility: VisibilityLevel;
  music_preferences: MusicPreference[];
};

export type ProfileUpdate = {
  public_name?: string | null;
  bio?: string | null;
  birthdate?: string | null;
  bio_visibility?: VisibilityLevel;
  birthdate_visibility?: VisibilityLevel;
  music_preferences_visibility?: VisibilityLevel;
  friends_visibility?: VisibilityLevel;
  music_preferences?: MusicPreference[];
};

export type Friend = { id: number; public_name: string; bio: string | null };

export type FriendInvite = {
  other_user_id: number;
  other_user_name: string;
  direction: 'sent' | 'received';
  status: string;
};

export type Device = {
  id: string;
  name: string;
  platform: string;
  model: string;
  app_version: string;
  created_at: string;
  last_seen_at: string;
  is_current: boolean;
};

export type PlaylistPermission = {
  id: number;
  title: string;
  visibility: 'public' | 'private';
  edit_rule: 'everyone_edit' | 'invited_only_edit';
  role: 'owner' | 'editor' | 'viewer';
  can_edit: boolean;
};

export type EventPermission = {
  id: number;
  title: string;
  visibility: 'public' | 'private';
  vote_rule: 'everyone' | 'invited_only' | 'location_time_restricted';
  role: 'host' | 'guest';
  invitation_status: 'pending' | 'accepted' | 'declined' | null;
};

export type Permissions = { playlists: PlaylistPermission[]; events: EventPermission[] };

// Profile

export function Get_my_profile(): Promise<Profile> {
  return apiFetch<Profile>('/users/me/profile');
}

export function Get_user_profile(userId: number): Promise<Profile> {
  return apiFetch<Profile>(`/users/${userId}/profile`);
}

export function Update_my_profile(data: ProfileUpdate): Promise<Profile> {
  return apiFetch<Profile>('/users/me/profile', { method: 'PATCH', body: JSON.stringify(data) });
}

// Friends

export function Get_my_friends(): Promise<Friend[]> {
  return apiFetch<Friend[]>('/users/me/friends');
}

export function Get_user_friends(userId: number): Promise<Friend[]> {
  return apiFetch<Friend[]>(`/users/${userId}/friends`);
}

export function Delete_friend(friendId: number): Promise<void> {
  return apiFetch<void>(`/users/me/friends/${friendId}`, { method: 'DELETE' });
}

// Friend invites

export function Get_my_invites(): Promise<FriendInvite[]> {
  return apiFetch<FriendInvite[]>('/users/me/invites');
}

export function Send_friend_invite(publicName: string): Promise<FriendInvite> {
  return apiFetch<FriendInvite>('/users/me/invites', {
    method: 'POST',
    body: JSON.stringify({ public_name: publicName }),
  });
}

export function Accept_friend_invite(otherUserId: number): Promise<Friend> {
  return apiFetch<Friend>(`/users/me/invites/${otherUserId}/accept`, { method: 'POST' });
}

export function Delete_friend_invite(otherUserId: number): Promise<void> {
  return apiFetch<void>(`/users/me/invites/${otherUserId}`, { method: 'DELETE' });
}

// Devices

export function Get_my_devices(): Promise<Device[]> {
  return apiFetch<Device[]>('/users/me/devices');
}

export function Rename_device(id: string, name: string): Promise<Device> {
  return apiFetch<Device>(`/users/me/devices/${id}`, {
    method: 'PATCH',
    body: JSON.stringify({ name }),
  });
}

export function Revoke_device(id: string): Promise<void> {
  return apiFetch<void>(`/users/me/devices/${id}`, { method: 'DELETE' });
}

// Permissions

export function Get_my_permissions(): Promise<Permissions> {
  return apiFetch<Permissions>('/users/me/permissions');
}

export function Leave_playlist(playlistId: number): Promise<void> {
  return apiFetch<void>(`/users/me/permissions/playlists/${playlistId}`, { method: 'DELETE' });
}

export function Error_message(error: unknown, fallback = 'Une erreur est survenue.'): string {
  return error instanceof Error ? error.message : fallback;
}
