import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Linking, Platform, Switch, Text, View } from 'react-native';
import Ionicons from '@expo/vector-icons/Ionicons';
import { RecordingPresets, requestRecordingPermissionsAsync, setAudioModeAsync, useAudioRecorder, useAudioRecorderState } from 'expo-audio';
import * as DocumentPicker from 'expo-document-picker';
import * as FileSystem from 'expo-file-system/legacy';
import { useRouter } from 'expo-router';
import type { AudioFile } from './types';
import * as api from './api';
import { AudioButton, Button, clock, Copy, Heading, message, Notice, Page, s, usePalette } from './ui';

export default function RecordScreen() {
  const router = useRouter();
  const p = usePalette(); const recorder = useAudioRecorder({...RecordingPresets.HIGH_QUALITY, isMeteringEnabled: true});
  const state = useAudioRecorderState(recorder, 150); const [file, setFile] = useState<AudioFile | null>(null);
  const [consent, setConsent] = useState(false); const [error, setError] = useState(''); const [denied, setDenied] = useState(false);
  const [busy, setBusy] = useState(false); const [step, setStep] = useState(''); const [levels, setLevels] = useState<number[]>([]);
  const stopping = useRef(false); const uploadedId = useRef<string | null>(null); const ownFile = useRef<string | null>(null);
  const discardLocal = useCallback(async () => {
    const uri = ownFile.current; ownFile.current = null; if (!uri) return;
    if (Platform.OS === 'web') URL.revokeObjectURL(uri);
    else await FileSystem.deleteAsync(uri, {idempotent: true}).catch(() => {});
  }, []);
  const stop = useCallback(async () => {
    if (stopping.current) return; stopping.current = true;
    try {
      await recorder.stop(); await setAudioModeAsync({allowsRecording: false, playsInSilentMode: true});
      const uri = recorder.uri;
      if (uri) { ownFile.current = uri; setFile({uri, name: Platform.OS === 'web' ? 'escuta.webm' : 'escuta.m4a', mimeType: Platform.OS === 'web' ? 'audio/webm' : 'audio/mp4'}); }
    } catch (e) { setError(message(e)); } finally { stopping.current = false; }
  }, [recorder]);
  useEffect(() => {
    if (!state.isRecording) return;
    const timer = setInterval(() => {
      const status = recorder.getStatus();
      if (status.metering != null) setLevels(previous => [...previous.slice(-31), Math.max(0.03, Math.min(1, (status.metering! + 60) / 60))]);
      if (status.isRecording && status.durationMillis >= 59000) void stop();
    }, 150);
    return () => clearInterval(timer);
  }, [state.isRecording, recorder, stop]);
  useEffect(() => () => {
    try { if (recorder.getStatus().isRecording) void recorder.stop().catch(() => {}); } catch { /* Hook may already have released the native object. */ }
    void discardLocal();
  }, [recorder, discardLocal]);
  async function start() {
    setError(''); setDenied(false);
    try {
      const permission = await requestRecordingPermissionsAsync();
      if (!permission.granted) { setDenied(true); throw new Error('Autorize o microfone nas configurações ou envie um arquivo.'); }
      await discardLocal(); setFile(null); setConsent(false); setLevels([]);
      await setAudioModeAsync({allowsRecording: true, playsInSilentMode: true});
      await recorder.prepareToRecordAsync(); recorder.record();
    } catch (e) { setError(message(e)); }
  }
  async function pick() {
    try {
      const picked = await DocumentPicker.getDocumentAsync({type: ['audio/*', 'video/webm', 'video/mp4'], copyToCacheDirectory: true});
      if (picked.canceled) return; const asset = picked.assets[0];
      if ((asset.size || 0) > 20 * 1024 * 1024) throw new Error('Escolha um arquivo de até 20 MB.');
      await discardLocal(); ownFile.current = asset.uri;
      setFile({uri: asset.uri, name: asset.name, mimeType: asset.mimeType || 'audio/wav', size: asset.size, file: asset.file});
      setConsent(false); setError('');
    } catch (e) { setError(message(e)); }
  }
  async function submit() {
    if (!file || !consent || busy) return; setBusy(true); setError('');
    try {
      if (!uploadedId.current) { setStep('Enviando áudio'); const recording = await api.upload(file); uploadedId.current = recording.id; }
      setStep('Solicitando análise'); const job = await api.identify(uploadedId.current);
      uploadedId.current = null; await discardLocal(); router.replace({pathname: '/Result', params: {id: job.id}});
    } catch (e) { setError(message(e)); } finally { setBusy(false); setStep(''); }
  }
  async function cancel() {
    try {
      if (state.isRecording) await recorder.stop();
      if (uploadedId.current) { await api.deleteRecording(uploadedId.current); uploadedId.current = null; }
      await discardLocal(); setFile(null); setConsent(false); setLevels([]); await setAudioModeAsync({allowsRecording: false});
    } catch (e) { setError(message(e)); }
  }
  return <Page><Heading>{state.isRecording ? 'A natureza está falando.' : file ? 'Pronto para analisar.' : 'Vamos escutar.'}</Heading>
    <Copy muted style={{marginTop: 12}}>Grave de 1 a 60 segundos. Escolha um lugar seguro e mantenha o celular firme.</Copy>
    <View style={[s.recordingPanel, {backgroundColor: p.surface}]}>
      <Ionicons name={state.isRecording ? 'radio-outline' : 'mic-outline'} size={42} color={p.accent}/>
      <Text style={[s.timer, {color: p.ink}]}>{clock(state.durationMillis / 1000)}</Text>
      {state.isRecording ? <View accessibilityLabel="Nível real do microfone" style={s.waveform}>
        {levels.map((value, index) => <View key={index} style={{height: 4 + value * 55, width: 5, borderRadius: 3, backgroundColor: p.accent}}/>)}</View> : null}
      <Copy muted>{file ? file.name : state.isRecording ? 'Gravando pelo microfone' : 'O microfone está desligado'}</Copy>
    </View><Notice text={error}/>
    {denied && Platform.OS !== 'web' ? <Button secondary title="Abrir permissões" onPress={() => void Linking.openSettings()}/> : null}
    {state.isRecording ? <Button title="Parar gravação" icon="stop-outline" onPress={() => void stop()}/> : !file ? <>
      <Button title="Iniciar gravação" icon="mic-outline" onPress={() => void start()}/>
      <Button secondary title="Escolher arquivo" icon="document-outline" onPress={() => void pick()}/>
    </> : <>
      <AudioButton source={{uri: file.uri}} title="Conferir áudio"/>
      <View style={[s.consent, {borderColor: p.line}]}><View style={{flex: 1, gap: 5}}>
        <Copy style={{fontWeight: '600'}}>Permitir envio deste áudio</Copy>
        <Copy muted>O áudio será enviado ao servidor. Pode conter vozes de pessoas. A retenção padrão é de 7 dias; você pode excluir antes no histórico.</Copy>
      </View><Switch accessibilityLabel="Permitir envio deste áudio ao servidor" value={consent} onValueChange={setConsent} disabled={busy}/></View>
      <Button title={step || 'Analisar áudio'} icon="search-outline" disabled={!consent} busy={busy} onPress={() => void submit()}/>
    </>}
    {(state.isRecording || file) ? <Button secondary title="Cancelar e descartar áudio" disabled={busy} onPress={() => void cancel()}/> : null}
  </Page>;
}
