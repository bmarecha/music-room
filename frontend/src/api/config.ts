import Constants from 'expo-constants';
import { NativeModules } from 'react-native';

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
