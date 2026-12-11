import * as WebBrowser from 'expo-web-browser';
import { Alert } from 'react-native';

const GOOGLE_CLIENT_ID = process.env.EXPO_PUBLIC_GOOGLE_CLIENT_ID ?? '';
const NATIVE_REDIRECT_URI = 'musicroom://auth/callback';

export async function promptNativeGoogleSignIn(): Promise<string | null> {
  if (!GOOGLE_CLIENT_ID) {
    const mockSuffix = Date.now().toString().slice(-4);
    const mockEmail = `user_${mockSuffix}@gmail.com`;
    const mockId = `google_${Date.now()}`;
    const mockName = `Google User ${mockSuffix}`;

    Alert.alert(
      'Mode Développeur Google',
      `Connexion simulée avec ${mockEmail} (pas de EXPO_PUBLIC_GOOGLE_CLIENT_ID configuré).`,
    );
    return `mock:${mockId}:${mockEmail}:${mockName}`;
  }

  try {
    const authUrl =
      `https://accounts.google.com/o/oauth2/v2/auth?` +
      `client_id=${encodeURIComponent(GOOGLE_CLIENT_ID)}` +
      `&response_type=id_token` +
      `&scope=${encodeURIComponent('openid email profile')}` +
      `&redirect_uri=${encodeURIComponent(NATIVE_REDIRECT_URI)}` +
      `&nonce=${Math.random().toString(36).substring(7)}`;

    const result = await WebBrowser.openAuthSessionAsync(authUrl, NATIVE_REDIRECT_URI);
    if (result.type === 'success' && result.url) {
      const match = result.url.match(/id_token=([^&]+)/);
      if (match?.[1]) {
        return decodeURIComponent(match[1]);
      }
    }
    return null;
  } catch (error) {
    Alert.alert('Erreur Google', error instanceof Error ? error.message : 'Connexion annulée');
    return null;
  }
}
