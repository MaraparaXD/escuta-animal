import AsyncStorage from '@react-native-async-storage/async-storage';
import * as SecureStore from 'expo-secure-store';
import { File } from 'expo-file-system';
import { fetch } from 'expo/fetch';
import { Platform } from 'react-native';
import type { AudioFile, Job, Species } from './types';

const DEFAULT_URL = process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8000';
let base = DEFAULT_URL;
let token: string | null = null;
let sessionRequest: Promise<string> | null = null;
const TOKEN_KEY = 'escuta-session';

async function storeToken(value: string | null) {
  if (Platform.OS === 'web') {
    if (value) sessionStorage.setItem(TOKEN_KEY, value); else sessionStorage.removeItem(TOKEN_KEY);
  } else if (value) await SecureStore.setItemAsync(TOKEN_KEY, value);
  else await SecureStore.deleteItemAsync(TOKEN_KEY);
}

export async function initialize() {
  base = (await AsyncStorage.getItem('escuta-api')) || DEFAULT_URL;
  token = Platform.OS === 'web' ? sessionStorage.getItem(TOKEN_KEY) : await SecureStore.getItemAsync(TOKEN_KEY);
}
export function apiUrl() { return base; }
export async function setApiUrl(value: string) {
  const parsed = new URL(value);
  if (!['http:', 'https:'].includes(parsed.protocol) || parsed.username || parsed.password || parsed.search || parsed.hash) {
    throw new Error('Informe um endereço HTTP ou HTTPS válido, sem credenciais.');
  }
  const localHost = /^(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+)$/.test(parsed.hostname);
  const previewLocal = process.env.EXPO_PUBLIC_ALLOW_LOCAL_HTTP === 'true' && localHost;
  if (!__DEV__ && parsed.protocol !== 'https:' && !previewLocal) throw new Error('Use HTTPS ou o endereço da rede local nesta versão de teste.');
  base = value.replace(/\/+$/, ''); token = null;
  await storeToken(null); await AsyncStorage.setItem('escuta-api', base);
}

async function call<T>(path: string, init: RequestInit = {}, authenticated = true, retrySession = true): Promise<T> {
  const auth = authenticated ? await session() : null;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 30000);
  try {
    const response = await fetch(`${base}${path}`, {
      ...init, signal: controller.signal,
      headers: {...(auth ? {Authorization: `Bearer ${auth}`} : {}), ...init.headers},
    });
    if (response.status === 401 && authenticated && retrySession) {
      // Sessions are intentionally server-side and can disappear after a reset,
      // retention cleanup or a move to another API. Recover without asking the
      // user to clear the app data. Only discard the token used by this request
      // so concurrent requests cannot erase a newer session.
      if (token === auth) {
        token = null;
        await storeToken(null);
      }
      return call<T>(path, init, authenticated, false);
    }
    if (!response.ok) {
      let detail = 'Não foi possível concluir a solicitação.';
      try { const body = await response.json(); if (typeof body.detail === 'string') detail = body.detail; } catch {}
      throw new Error(detail);
    }
    return response.status === 204 ? undefined as T : await response.json();
  } catch (error) {
    if (error instanceof Error && (error.name === 'AbortError' || error.message.includes('fetch') || error.message.includes('Network'))) {
      throw new Error('Sem conexão com o servidor. Verifique a rede e o endereço em Configurações.');
    }
    throw error;
  } finally { clearTimeout(timeout); }
}

async function session(): Promise<string> {
  if (token) return token;
  if (!sessionRequest) sessionRequest = (async () => {
    const result = await call<{token: string}>('/api/v1/sessions', {method: 'POST'}, false);
    token = result.token; await storeToken(token); return token;
  })().finally(() => { sessionRequest = null; });
  return sessionRequest;
}

export async function upload(file: AudioFile) {
  const form = new FormData();
  if (Platform.OS === 'web') {
    const blob = file.file || await (await fetch(file.uri)).blob();
    form.append('file', blob, file.name);
  } else {
    // Expo SDK 58's fetch accepts File/Blob bytes, not RN's legacy {uri, name, type} part.
    form.append('file', new File(file.uri));
  }
  form.append('consent', 'true');
  return call<{id: string; duration: number}>('/api/v1/recordings', {method: 'POST', body: form});
}
export const identify = (recording_id: string) => call<Job>('/api/v1/identifications', {
  method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({recording_id}),
});
export const getJob = (id: string) => call<Job>(`/api/v1/identifications/${id}`);
export const getHistory = () => call<Job[]>('/api/v1/identifications?limit=100');
export const deleteJob = (id: string) => call<void>(`/api/v1/identifications/${id}`, {method: 'DELETE'});
export const deleteRecording = (id: string) => call<void>(`/api/v1/recordings/${id}`, {method: 'DELETE'});
export async function deleteSession() {
  await call('/api/v1/session', {method: 'DELETE'}); token = null; await storeToken(null);
}
export const getSpecies = (query = '') => call<Species[]>(`/api/v1/species?${query}`, {}, false);
export const getSpeciesById = (id: string) => call<Species>(`/api/v1/species/${encodeURIComponent(id)}`, {}, false);
export const health = () => call<{model_ready: boolean; validated_species: number; retention_days: number}>('/health', {}, false);
export async function audioSource(id: string) {
  return {uri: `${base}/api/v1/recordings/${id}/audio`, headers: {Authorization: `Bearer ${await session()}`}};
}
