import Constants from 'expo-constants';
import * as SecureStore from 'expo-secure-store';
import { NativeModules, Platform } from 'react-native';

type SourceCodeModule = {
  getConstants?: () => { scriptURL?: string };
  scriptURL?: string;
};

function resolveApiUrl(): string {
  // When running behind the Metro tunnel (make android-up), route API calls through Metro's /api proxy.
  if (process.env.EXPO_PUBLIC_USE_METRO_PROXY === 'true') {
    const sourceCode = (NativeModules as { SourceCode?: SourceCodeModule }).SourceCode;
    const scriptURL = sourceCode?.getConstants?.()?.scriptURL ?? sourceCode?.scriptURL;
    const origin = scriptURL?.match(/^(https?:\/\/[^/]+)/)?.[1];
    if (origin) {
      return `${origin}/api/v1`;
    }

    const hostUri = Constants.expoConfig?.hostUri;
    if (hostUri) {
      const scheme = hostUri.includes('exp.direct') ? 'https' : 'http';
      return `${scheme}://${hostUri}/api/v1`;
    }
  }

  if (process.env.EXPO_PUBLIC_API_URL) {
    return process.env.EXPO_PUBLIC_API_URL;
  }

  return 'http://localhost:8000/api/v1';
}

// Backend address, configurable for tests through EXPO_PUBLIC_API_URL (see .env.example).
export const API_URL = resolveApiUrl();

const API_URL_KEY = 'musicroom_api_url';

let Current_api_url = API_URL;

export function Get_api_url(): string {
  return Current_api_url;
}

export function Clean_api_url(url: string): string {
  return url.trim().replace(/\/+$/, '');
}

export function Is_valid_api_url(url: string): boolean {
  return /^https?:\/\/[^\s/]+/.test(Clean_api_url(url));
}

async function Read_saved_api_url(): Promise<string | null> {
  if (Platform.OS === 'web') {
    return localStorage.getItem(API_URL_KEY);
  }
  return SecureStore.getItemAsync(API_URL_KEY);
}

async function Write_saved_api_url(url: string): Promise<void> {
  if (Platform.OS === 'web') {
    localStorage.setItem(API_URL_KEY, url);
    return;
  }
  await SecureStore.setItemAsync(API_URL_KEY, url);
}

export async function Load_saved_api_url(): Promise<void> {
  try {
    const saved = await Read_saved_api_url();
    if (saved) {
      Current_api_url = saved;
    }
  } catch {
    Current_api_url = API_URL;
  }
}

export async function Save_api_url(url: string): Promise<void> {
  Current_api_url = Clean_api_url(url);
  try {
    await Write_saved_api_url(Current_api_url);
  } catch {
    return;
  }
}
