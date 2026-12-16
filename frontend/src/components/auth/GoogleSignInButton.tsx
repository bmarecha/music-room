import { useEffect, useRef, useState } from 'react';
import { Platform, Pressable, StyleSheet, Text, View } from 'react-native';

import { promptNativeGoogleSignIn } from '@/utils/oauth';

type GoogleCredentialResponse = {
  credential: string;
};

type GoogleIdentityServices = {
  accounts: {
    id: {
      initialize: (config: {
        client_id: string;
        callback: (response: GoogleCredentialResponse) => void;
        use_fedcm_for_button: boolean;
      }) => void;
      renderButton: (
        parent: HTMLElement,
        options: {
          theme: 'outline';
          size: 'large';
          text: 'continue_with';
          shape: 'rectangular';
          width: number;
          locale: 'fr';
        },
      ) => void;
    };
  };
};

declare global {
  interface Window {
    google?: GoogleIdentityServices;
  }
}

type GoogleSignInButtonProps = {
  onCredential: (idToken: string) => Promise<void>;
  onError: (message: string) => void;
  nativeLabel?: string;
};

const GOOGLE_CLIENT_ID = process.env.EXPO_PUBLIC_GOOGLE_CLIENT_ID ?? '';
let googleIdentityServicesPromise: Promise<GoogleIdentityServices> | null = null;
let activeCredentialHandler:
  | ((response: GoogleCredentialResponse) => void)
  | null = null;
let initializedClientId: string | null = null;

function loadGoogleIdentityServices(): Promise<GoogleIdentityServices> {
  if (window.google) {
    return Promise.resolve(window.google);
  }

  if (!googleIdentityServicesPromise) {
    googleIdentityServicesPromise = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = 'https://accounts.google.com/gsi/client';
      script.async = true;
      script.onload = () => {
        if (window.google) {
          resolve(window.google);
        } else {
          reject(new Error('Google Identity Services failed to initialize.'));
        }
      };
      script.onerror = () => {
        googleIdentityServicesPromise = null;
        reject(new Error('Could not load Google Identity Services.'));
      };
      document.head.appendChild(script);
    });
  }

  return googleIdentityServicesPromise;
}

export function GoogleSignInButton({
  onCredential,
  onError,
  nativeLabel = 'Continuer avec Google',
}: GoogleSignInButtonProps) {
  const [error, setError] = useState<string | null>(null);
  const buttonContainer = useRef<HTMLDivElement>(null);
  const onCredentialRef = useRef(onCredential);
  const onErrorRef = useRef(onError);

  useEffect(() => {
    onCredentialRef.current = onCredential;
    onErrorRef.current = onError;
  }, [onCredential, onError]);

  useEffect(() => {
    if (Platform.OS !== 'web') {
      return;
    }
    if (!GOOGLE_CLIENT_ID) {
      setError('Configure EXPO_PUBLIC_GOOGLE_CLIENT_ID pour activer Google.');
      return;
    }

    const container = buttonContainer.current;
    let cancelled = false;
    void loadGoogleIdentityServices()
      .then((google) => {
        if (cancelled || !container) {
          return;
        }

        activeCredentialHandler = (response) => {
          if (!response.credential) {
            onErrorRef.current('Google n’a pas renvoyé de jeton valide.');
            return;
          }
          void onCredentialRef.current(response.credential).catch((reason: unknown) => {
            onErrorRef.current(
              reason instanceof Error ? reason.message : 'Connexion Google impossible',
            );
          });
        };

        if (initializedClientId !== GOOGLE_CLIENT_ID) {
          google.accounts.id.initialize({
            client_id: GOOGLE_CLIENT_ID,
            callback: (response) => activeCredentialHandler?.(response),
            use_fedcm_for_button: true,
          });
          initializedClientId = GOOGLE_CLIENT_ID;
        }

        google.accounts.id.renderButton(container, {
          theme: 'outline',
          size: 'large',
          text: 'continue_with',
          shape: 'rectangular',
          width: 320,
          locale: 'fr',
        });
      })
      .catch((reason: unknown) => {
        if (!cancelled) {
          setError(reason instanceof Error ? reason.message : 'Connexion Google impossible');
        }
      });

    return () => {
      cancelled = true;
      container?.replaceChildren();
      activeCredentialHandler = null;
    };
  }, []);

  if (Platform.OS === 'web') {
    return (
      <View style={styles.webButton}>
        <div ref={buttonContainer} />
        {error && <Text style={styles.error}>{error}</Text>}
      </View>
    );
  }

  const handlePress = async () => {
    try {
      const idToken = await promptNativeGoogleSignIn();
      if (idToken) {
        await onCredential(idToken);
      }
    } catch (reason) {
      onError(reason instanceof Error ? reason.message : 'Connexion Google impossible');
    }
  };

  return (
    <Pressable style={styles.nativeButton} onPress={handlePress}>
      <Text style={styles.nativeText}>{nativeLabel}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  webButton: {
    alignItems: 'center',
    minHeight: 44,
  },
  error: {
    color: '#D93025',
    fontSize: 14,
    marginTop: 8,
  },
  nativeButton: {
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 8,
    paddingVertical: 14,
    alignItems: 'center',
  },
  nativeText: {
    fontSize: 16,
    fontWeight: '500',
    color: '#111',
  },
});
