import * as AuthSession from 'expo-auth-session';
import * as WebBrowser from 'expo-web-browser';
import { Alert, Platform } from 'react-native';

WebBrowser.maybeCompleteAuthSession();

const ANDROID_GOOGLE_CLIENT_ID = process.env.EXPO_PUBLIC_ANDROID_GOOGLE_CLIENT_ID ?? '';
const WEB_GOOGLE_CLIENT_ID = process.env.EXPO_PUBLIC_GOOGLE_CLIENT_ID ?? '';

const GOOGLE_DISCOVERY: AuthSession.DiscoveryDocument = {
  authorizationEndpoint: 'https://accounts.google.com/o/oauth2/v2/auth',
  tokenEndpoint: 'https://oauth2.googleapis.com/token',
};

export async function promptNativeGoogleSignIn(): Promise<string | null> {
  const clientId = Platform.OS === 'android' ? ANDROID_GOOGLE_CLIENT_ID : WEB_GOOGLE_CLIENT_ID;

  if (!clientId) {
    Alert.alert(
      'Google indisponible',
      Platform.OS === 'android'
        ? 'Configurez GOOGLE_CLIENT_ID (client OAuth Android) pour activer Google sur Android.'
        : 'Configurez EXPO_PUBLIC_GOOGLE_CLIENT_ID pour activer Google.',
    );
    return null;
  }

  try {
    const clientPrefix = clientId.replace(/\.apps\.googleusercontent\.com$/, '');
    const redirectUri = AuthSession.makeRedirectUri({
      native: `com.googleusercontent.apps.${clientPrefix}:/oauth2redirect`,
    });

    const request = new AuthSession.AuthRequest({
      clientId,
      scopes: ['openid', 'email', 'profile'],
      redirectUri,
      usePKCE: true,
      responseType: AuthSession.ResponseType.Code,
    });

    const result = await request.promptAsync(GOOGLE_DISCOVERY);
    if (result.type !== 'success' || !result.params?.code) {
      return null;
    }

    const tokenResponse = await AuthSession.exchangeCodeAsync(
      {
        clientId,
        code: result.params.code,
        redirectUri,
        extraParams: request.codeVerifier
          ? { code_verifier: request.codeVerifier }
          : undefined,
      },
      GOOGLE_DISCOVERY,
    );

    if (!tokenResponse.idToken) {
      Alert.alert('Erreur Google', 'Google n’a pas renvoyé de jeton d’identité valide.');
      return null;
    }

    return tokenResponse.idToken;
  } catch (error) {
    Alert.alert('Erreur Google', error instanceof Error ? error.message : 'Connexion annulée');
    return null;
  }
}
