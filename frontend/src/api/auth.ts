import { apiFetch } from './client';

export type Device = { id: string; name: string; platform: string; model: string;
  app_version: string; created_at: string; last_seen_at: string; is_current: boolean };

export const getMyDevices = () => apiFetch<Device[]>('/users/me/devices');
export const renameDevice = (id: string, name: string) =>
  apiFetch<Device>(`/users/me/devices/${id}`, { method: 'PATCH', body: JSON.stringify({ name }) });
export const revokeDevice = (id: string) =>
  apiFetch<void>(`/users/me/devices/${id}`, { method: 'DELETE' });
export const logoutDevice = () => apiFetch<void>('/auth/logout', { method: 'POST' });
export const getMyPermissions = () => apiFetch<Permissions>('/users/me/permissions');
export const leavePlaylist = (id: number) =>
  apiFetch<void>(`/users/me/permissions/playlists/${id}`, { method: 'DELETE' });

export type User = {
  id: number;
  email: string | null;
  public_name: string;
  bio: string | null;
  birthdate: string | null;
  bio_visibility: 'public' | 'friends' | 'private';
  birthdate_visibility: 'public' | 'friends' | 'private';
  music_preferences_visibility: 'public' | 'friends' | 'private';
  friends_visibility: 'public' | 'friends' | 'private';
  subscription_type: 'free' | 'paid';
  google_id: string | null;
  is_email_validated: boolean;
  created_at: string;
};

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

export type Friend = {
  id: number;
  public_name: string;
  bio: string | null;
};

export type FriendInvite = {
  other_user_id: number;
  other_user_name: string;
  direction: 'sent' | 'received';
  status: string;
};

export type TokenResponse = {
  access_token: string;
  token_type: string;
  is_email_validated: boolean;
  user: User;
};

export type MessageResponse = {
  message: string;
};

export function login(email: string, password: string): Promise<TokenResponse> {
  return apiFetch<TokenResponse>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
}

export function register(
  email: string,
  password: string,
  public_name: string,
): Promise<TokenResponse> {
  return apiFetch<TokenResponse>('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, password, public_name }),
  });
}

export function verifyEmail(token: string): Promise<MessageResponse> {
  return apiFetch<MessageResponse>('/auth/verify-email', {
    method: 'POST',
    body: JSON.stringify({ token }),
  });
}

export function resendVerification(email: string): Promise<MessageResponse> {
  return apiFetch<MessageResponse>('/auth/resend-verification', {
    method: 'POST',
    body: JSON.stringify({ email }),
  });
}

export function forgotPassword(email: string): Promise<MessageResponse> {
  return apiFetch<MessageResponse>('/auth/forgot-password', {
    method: 'POST',
    body: JSON.stringify({ email }),
  });
}

export function resetPassword(token: string, new_password: string): Promise<MessageResponse> {
  return apiFetch<MessageResponse>('/auth/reset-password', {
    method: 'POST',
    body: JSON.stringify({ token, new_password }),
  });
}

export function googleOAuth(id_token: string): Promise<TokenResponse> {
  return apiFetch<TokenResponse>('/auth/oauth/google', {
    method: 'POST',
    body: JSON.stringify({ id_token }),
  });
}

export function linkGoogleAccount(id_token: string): Promise<User> {
  return apiFetch<User>('/auth/oauth/link/google', {
    method: 'POST',
    body: JSON.stringify({ id_token }),
  });
}

export function getMe(): Promise<User> {
  return apiFetch<User>('/users/me');
}

export function getMyProfile(): Promise<Profile> {
  return apiFetch<Profile>('/users/me/profile');
}

export function updateMyProfile(payload: ProfileUpdate): Promise<Profile> {
  return apiFetch<Profile>('/users/me/profile', {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
}

export function getUserProfile(userId: number): Promise<Profile> {
  return apiFetch<Profile>(`/users/${userId}/profile`);
}

export function getMyFriends(): Promise<Friend[]> {
  return apiFetch<Friend[]>('/users/me/friends');
}

export function getUserFriends(userId: number): Promise<Friend[]> {
  return apiFetch<Friend[]>(`/users/${userId}/friends`);
}

export function deleteFriend(friendId: number): Promise<void> {
  return apiFetch<void>(`/users/me/friends/${friendId}`, {
    method: 'DELETE',
  });
}

export function getMyInvites(): Promise<FriendInvite[]> {
  return apiFetch<FriendInvite[]>('/users/me/invites');
}

export function sendFriendInvite(publicName: string): Promise<FriendInvite> {
  return apiFetch<FriendInvite>('/users/me/invites', {
    method: 'POST',
    body: JSON.stringify({ public_name: publicName }),
  });
}

export function acceptFriendInvite(otherUserId: number): Promise<Friend> {
  return apiFetch<Friend>(`/users/me/invites/${otherUserId}/accept`, {
    method: 'POST',
  });
}

export function deleteFriendInvite(otherUserId: number): Promise<void> {
  return apiFetch<void>(`/users/me/invites/${otherUserId}`, {
    method: 'DELETE',
  });
}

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

export type Permissions = {
  playlists: PlaylistPermission[];
  events: EventPermission[];
};