import { useState } from 'react';
import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';

import { API_URL, Clean_api_url, Get_api_url, Is_valid_api_url, Save_api_url } from '@/api/config';

async function Is_server_reachable(url: string): Promise<boolean> {
  try {
    const response = await fetch(`${Clean_api_url(url)}/health`);
    return response.ok;
  } catch {
    return false;
  }
}

export function Server_address_form() {
  const [is_open, Set_is_open] = useState(false);
  const [address, Set_address] = useState(Get_api_url());
  const [status, Set_status] = useState('');
  const [is_busy, Set_is_busy] = useState(false);

  const Save_address = async (url: string) => {
    if (!Is_valid_api_url(url)) {
      Set_status('Adresse invalide (ex : http://192.168.1.10:8000/api/v1)');
      return;
    }
    Set_is_busy(true);
    Set_status('Test du serveur…');
    const reachable = await Is_server_reachable(url);
    await Save_api_url(url);
    Set_address(Get_api_url());
    Set_is_busy(false);
    if (reachable) {
      Set_status('Serveur joignable, adresse enregistrée');
      return;
    }
    Set_status('Adresse enregistrée, mais le serveur ne répond pas');
  };

  if (!is_open) {
    return (
      <Pressable onPress={() => Set_is_open(true)} style={styles.toggle}>
        <Text style={styles.small}>Serveur : {Get_api_url()}</Text>
      </Pressable>
    );
  }

  return (
    <View style={styles.box}>
      <Text style={styles.label}>Adresse du serveur</Text>
      <TextInput
        style={styles.input}
        value={address}
        onChangeText={Set_address}
        autoCapitalize="none"
        autoCorrect={false}
        keyboardType="url"
        placeholder={API_URL}
        placeholderTextColor="#888"
      />
      <View style={styles.row}>
        <Pressable
          style={[styles.button, styles.primary, is_busy && styles.disabled]}
          disabled={is_busy}
          onPress={() => Save_address(address)}
        >
          <Text style={styles.primary_text}>Enregistrer</Text>
        </Pressable>
        <Pressable
          style={[styles.button, styles.secondary]}
          disabled={is_busy}
          onPress={() => Save_address(API_URL)}
        >
          <Text style={styles.link}>Par défaut</Text>
        </Pressable>
        <Pressable style={styles.button} onPress={() => Set_is_open(false)}>
          <Text style={styles.link}>Fermer</Text>
        </Pressable>
      </View>
      {status !== '' && <Text style={styles.small}>{status}</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  toggle: { alignSelf: 'center', marginTop: 16 },
  box: {
    marginTop: 16,
    gap: 8,
    padding: 12,
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 8,
  },
  label: { fontSize: 14, fontWeight: '600', color: '#111' },
  input: {
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    color: '#111',
  },
  row: { flexDirection: 'row', gap: 8, flexWrap: 'wrap' },
  button: { borderRadius: 8, paddingVertical: 10, paddingHorizontal: 12 },
  primary: { backgroundColor: '#6C47FF' },
  secondary: { borderWidth: 1, borderColor: '#6C47FF' },
  primary_text: { color: '#fff', fontWeight: '600' },
  link: { color: '#6C47FF', fontWeight: '600' },
  disabled: { opacity: 0.5 },
  small: { fontSize: 12, color: '#666', textAlign: 'center' },
});
