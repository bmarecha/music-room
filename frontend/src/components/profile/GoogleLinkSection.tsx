import React, { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { linkGoogleAccount } from '@/api/auth';
import { GoogleSignInButton } from '@/components/auth/GoogleSignInButton';
import { useAuth } from '@/context/AuthContext';
import { Error_message } from './profile.service';

interface GoogleLinkSectionProps {
  onSuccess: () => void;
}

export function GoogleLinkSection({ onSuccess }: GoogleLinkSectionProps) {
  const { user } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const [linking, setLinking] = useState(false);

  const handleLink = async (idToken: string) => {
    setError(null);
    setLinking(true);
    try {
      await linkGoogleAccount(idToken);
      onSuccess();
    } catch (err) {
      setError(Error_message(err, 'Liaison Google impossible'));
    } finally {
      setLinking(false);
    }
  };

  const isLinked = Boolean(user?.google_id);

  return (
    <View style={styles.card}>
      <Text style={styles.title}>Compte Google</Text>
      {isLinked ? (
        <Text style={styles.linked}>✓ Compte Google lié</Text>
      ) : (
        <>
          <Text style={styles.details}>
            Lie ton compte Google pour pouvoir te connecter avec.
          </Text>
          <GoogleSignInButton
            onCredential={handleLink}
            onError={setError}
            nativeLabel={linking ? 'Liaison en cours…' : 'Lier mon compte Google'}
          />
        </>
      )}
      {error && <Text style={styles.errorText}>{error}</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: '#fff',
    padding: 16,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: '#eee',
    gap: 12,
    marginBottom: 12,
  },
  title: { fontSize: 15, fontWeight: '700', color: '#111' },
  details: { fontSize: 13, color: '#666' },
  linked: { fontSize: 14, fontWeight: '600', color: '#1E8E3E' },
  errorText: { color: '#ff4d4f', fontSize: 13 },
});
