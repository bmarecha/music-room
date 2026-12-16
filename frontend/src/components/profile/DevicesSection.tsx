import React, { useState } from 'react';
import { ActivityIndicator, Alert, Platform, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { useAuth } from '@/context/AuthContext';
import { profileService, type Device } from './profile.service';

interface DevicesSectionProps {
  devices: Device[];
  onSuccess: () => void;
}

const platformIcon: Record<string, string> = { ios: '📱', android: '🤖', web: '💻' };

function Time_ago(isoDate: string): string {
  const minutes = Math.floor((Date.now() - new Date(isoDate).getTime()) / 60000);
  if (minutes < 1) return "à l'instant";
  if (minutes < 60) return `il y a ${minutes} min`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `il y a ${hours} h`;
  return `il y a ${Math.floor(hours / 24)} j`;
}

function Confirm(message: string, onConfirm: () => void) {
  if (Platform.OS === 'web') {
    if (window.confirm(message)) onConfirm();
    return;
  }
  Alert.alert('Confirmation', message, [
    { text: 'Annuler', style: 'cancel' },
    { text: 'Déconnecter', style: 'destructive', onPress: onConfirm },
  ]);
}

export function DevicesSection({ devices, onSuccess }: DevicesSectionProps) {
  const { logout } = useAuth();
  const [editingId, setEditingId] = useState<string | null>(null);
  const [newName, setNewName] = useState('');
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleStartRename = (device: Device) => {
    setEditingId(device.id);
    setNewName(device.name);
  };

  const handleSaveRename = async (deviceId: string) => {
    if (!newName.trim()) return;
    setBusyId(deviceId);
    setError(null);
    try {
      await profileService.renameDevice(deviceId, newName.trim());
      setEditingId(null);
      onSuccess();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Renommage impossible');
    } finally {
      setBusyId(null);
    }
  };

  const handleRevoke = (device: Device) => {
    const message = device.is_current
      ? 'Te déconnecter de cet appareil ?'
      : `Déconnecter « ${device.name} » ?`;
    Confirm(message, async () => {
      if (device.is_current) {
        await logout();
        return;
      }
      setBusyId(device.id);
      setError(null);
      try {
        await profileService.revokeDevice(device.id);
        onSuccess();
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Déconnexion impossible');
      } finally {
        setBusyId(null);
      }
    });
  };

  return (
    <View style={styles.card}>
      <Text style={styles.title}>Appareils connectés ({devices.length})</Text>
      {error && <Text style={styles.errorText}>{error}</Text>}

      {devices.map((device) => (
        <View key={device.id} style={styles.row}>
          <Text style={styles.icon}>{platformIcon[device.platform] ?? '❔'}</Text>

          <View style={styles.infoCol}>
            {editingId === device.id ? (
              <TextInput
                style={styles.input}
                value={newName}
                onChangeText={setNewName}
                maxLength={100}
                autoFocus
              />
            ) : (
              <View style={styles.nameRow}>
                <Text style={styles.name}>{device.name}</Text>
                {device.is_current && (
                  <View style={styles.currentBadge}>
                    <Text style={styles.currentBadgeText}>Cet appareil</Text>
                  </View>
                )}
              </View>
            )}
            <Text style={styles.details}>
              {device.platform} · {device.model} · v{device.app_version}
            </Text>
            <Text style={styles.details}>Vu {Time_ago(device.last_seen_at)}</Text>
          </View>

          <View style={styles.actions}>
            {busyId === device.id ? (
              <ActivityIndicator color="#6C47FF" />
            ) : editingId === device.id ? (
              <>
                <Pressable style={styles.cancelBtn} onPress={() => setEditingId(null)}>
                  <Text style={styles.cancelBtnText}>Annuler</Text>
                </Pressable>
                <Pressable style={styles.actionBtn} onPress={() => handleSaveRename(device.id)}>
                  <Text style={styles.actionBtnText}>OK</Text>
                </Pressable>
              </>
            ) : (
              <>
                <Pressable style={styles.cancelBtn} onPress={() => handleStartRename(device)}>
                  <Text style={styles.cancelBtnText}>Renommer</Text>
                </Pressable>
                <Pressable style={styles.dangerBtn} onPress={() => handleRevoke(device)}>
                  <Text style={styles.actionBtnText}>Déconnecter</Text>
                </Pressable>
              </>
            )}
          </View>
        </View>
      ))}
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
  errorText: { color: '#ff4d4f', fontSize: 13 },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    paddingVertical: 8,
    borderTopWidth: 1,
    borderTopColor: '#f0f0f0',
  },
  icon: { fontSize: 24 },
  infoCol: { flex: 1, gap: 2 },
  nameRow: { flexDirection: 'row', alignItems: 'center', gap: 6, flexWrap: 'wrap' },
  name: { fontSize: 14, fontWeight: '600', color: '#111' },
  details: { fontSize: 12, color: '#888' },
  currentBadge: { backgroundColor: '#f2f0ff', paddingHorizontal: 6, paddingVertical: 2, borderRadius: 6 },
  currentBadgeText: { color: '#6C47FF', fontSize: 11, fontWeight: '600' },
  input: {
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 8,
    paddingHorizontal: 8,
    paddingVertical: 4,
    fontSize: 14,
  },
  actions: { flexDirection: 'row', gap: 6, alignItems: 'center' },
  actionBtn: { backgroundColor: '#6C47FF', paddingHorizontal: 10, paddingVertical: 6, borderRadius: 8 },
  dangerBtn: { backgroundColor: '#ff4d4f', paddingHorizontal: 10, paddingVertical: 6, borderRadius: 8 },
  actionBtnText: { color: '#fff', fontWeight: '600', fontSize: 12 },
  cancelBtn: { paddingHorizontal: 10, paddingVertical: 6, borderRadius: 8, borderWidth: 1, borderColor: '#ddd' },
  cancelBtnText: { color: '#666', fontWeight: '500', fontSize: 12 },
});