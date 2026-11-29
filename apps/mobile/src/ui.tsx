import React, { createContext, useContext, useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import Ionicons from '@expo/vector-icons/Ionicons';
import { useAudioPlayer, useAudioPlayerStatus } from 'expo-audio';
import * as api from './api';

export const light = {bg: '#F1F6F5', surface: '#FFFFFF', ink: '#173C36', muted: '#526B64', accent: '#175448',
  onAccent: '#FFFFFF', soft: '#D7E7DE', line: '#CAD9D3', warning: '#8A4111', warningBg: '#FFF0DF', error: '#A62626'};
export const dark = {bg: '#142A27', surface: '#1C3630', ink: '#EFF7F2', muted: '#ABC2B7', accent: '#A4DCC3',
  onAccent: '#153C30', soft: '#294B3D', line: '#3B5B4E', warning: '#FFD2A0', warningBg: '#48351F', error: '#FFB4AB'};
export const Theme = createContext(light);
export const usePalette = () => useContext(Theme);
export const message = (error: unknown) => error instanceof Error ? error.message : 'Não foi possível concluir. Tente novamente.';
export const clock = (seconds: number) => `${Math.floor(seconds / 60).toString().padStart(2, '0')}:${Math.floor(seconds % 60).toString().padStart(2, '0')}`;

export function Copy({children, muted = false, style}: {children: React.ReactNode; muted?: boolean; style?: object}) {
  const p = usePalette(); return <Text style={[s.body, {color: muted ? p.muted : p.ink}, style]}>{children}</Text>;
}
export function Heading({children}: {children: React.ReactNode}) {
  const p = usePalette(); return <Text accessibilityRole="header" style={[s.heading, {color: p.ink}]}>{children}</Text>;
}
export function Button({title, onPress, icon, secondary, disabled, busy, destructive}: {
  title: string; onPress: () => void; icon?: React.ComponentProps<typeof Ionicons>['name'];
  secondary?: boolean; disabled?: boolean; busy?: boolean; destructive?: boolean;
}) {
  const p = usePalette(); const color = destructive ? p.error : secondary ? p.accent : p.onAccent;
  return <Pressable accessibilityRole="button" accessibilityState={{disabled: disabled || busy, busy}}
    onPress={onPress} disabled={disabled || busy} style={({pressed}) => [s.button,
      {backgroundColor: secondary || destructive ? p.surface : p.accent, borderColor: destructive ? p.error : p.line,
        borderWidth: secondary || destructive ? 1 : 0, opacity: disabled || busy ? 0.5 : pressed ? 0.75 : 1}]}>
    {busy ? <ActivityIndicator color={color}/> : icon ? <Ionicons name={icon} size={21} color={color}/> : null}
    <Text style={[s.buttonText, {color}]}>{title}</Text>
  </Pressable>;
}
export function Notice({text}: {text: string}) {
  const p = usePalette(); return text ? <View accessibilityRole="alert" style={[s.notice, {backgroundColor: p.warningBg}]}>
    <Ionicons name="information-circle-outline" size={22} color={p.warning}/><Text style={[s.body, {color: p.warning, flex: 1}]}>{text}</Text>
  </View> : null;
}
export function Page({children}: {children: React.ReactNode}) {
  const p = usePalette(); return <ScrollView style={{flex: 1, backgroundColor: p.bg}} keyboardShouldPersistTaps="handled"
    contentContainerStyle={s.page}><View style={s.measure}>{children}</View></ScrollView>;
}
export function AudioButton({source, title = 'Ouvir áudio', start, end}: {source: {uri: string; headers?: Record<string,string>}; title?: string; start?: number; end?: number}) {
  const player = useAudioPlayer(source); const status = useAudioPlayerStatus(player); const [error, setError] = useState('');
  useEffect(() => { if (end != null && status.playing && status.currentTime >= end) player.pause(); }, [status.currentTime, status.playing, end, player]);
  return <View style={{gap: 8}}><Button secondary title={status.playing ? 'Pausar áudio' : title}
    icon={status.playing ? 'pause-outline' : 'play-outline'} onPress={() => {
      try { if (status.playing) player.pause(); else { if (start != null || status.didJustFinish) void player.seekTo(start || 0); player.play(); } }
      catch (e) { setError(message(e)); }
    }}/><Notice text={error}/></View>;
}
export function OriginalAudio({recordingId, start, end}: {recordingId: string; start?: number; end?: number}) {
  const [source, setSource] = useState<{uri: string; headers: Record<string, string>} | null>(null);
  useEffect(() => { let active = true; api.audioSource(recordingId).then(value => { if (active) setSource(value); }).catch(() => {}); return () => { active = false; }; }, [recordingId]);
  return source ? <AudioButton source={source} start={start} end={end} title={start != null ? 'Ouvir este trecho' : 'Ouvir minha gravação'}/> : null;
}
export const s = StyleSheet.create({
  page: {padding: 24, paddingBottom: 40, flexGrow: 1, alignItems: 'center'}, measure: {width: '100%', maxWidth: 620},
  body: {fontSize: 16, lineHeight: 24}, caption: {fontSize: 13, lineHeight: 20},
  heading: {fontFamily: 'Fraunces_600SemiBold', fontSize: 36, lineHeight: 43, letterSpacing: -0.6},
  brand: {flexDirection: 'row', alignItems: 'center', gap: 9, marginBottom: 34}, wordmark: {fontFamily: 'Fraunces_600SemiBold', fontSize: 27},
  listenArea: {alignItems: 'center', paddingVertical: 32, gap: 10},
  outerRing: {width: 208, height: 208, borderWidth: 1, borderRadius: 104, alignItems: 'center', justifyContent: 'center'},
  innerRing: {width: 174, height: 174, borderWidth: 1, borderRadius: 87, alignItems: 'center', justifyContent: 'center'},
  recordButton: {height: 138, width: 138, borderRadius: 69, alignItems: 'center', justifyContent: 'center'},
  button: {minHeight: 52, paddingVertical: 13, paddingHorizontal: 18, borderRadius: 14, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 10, marginVertical: 5},
  buttonText: {fontSize: 16, lineHeight: 23, fontWeight: '600', flexShrink: 1, textAlign: 'center'},
  fieldNote: {marginTop: 28, paddingTop: 23, paddingBottom: 20, borderTopWidth: 1, flexDirection: 'row', gap: 14},
  notice: {padding: 16, borderRadius: 12, flexDirection: 'row', alignItems: 'flex-start', gap: 10, marginVertical: 14},
  recordingPanel: {padding: 28, marginVertical: 24, borderRadius: 24, alignItems: 'center', gap: 14},
  timer: {fontSize: 48, fontVariant: ['tabular-nums'], fontWeight: '300'},
  waveform: {height: 65, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 3},
  consent: {flexDirection: 'row', alignItems: 'center', gap: 14, borderTopWidth: 1, paddingTop: 20, marginTop: 20, marginBottom: 15},
  processing: {flex: 1, padding: 32, paddingTop: 70, alignItems: 'center', justifyContent: 'center', gap: 24},
  resultMark: {height: 64, width: 64, borderRadius: 20, alignItems: 'center', justifyContent: 'center', marginBottom: 20},
  segment: {paddingVertical: 24, borderTopWidth: 1, gap: 10}, row: {flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap'},
  listItem: {paddingVertical: 20, borderBottomWidth: 1, gap: 10}, empty: {paddingVertical: 40, gap: 14, alignItems: 'flex-start'},
  input: {minHeight: 52, borderWidth: 1, borderRadius: 12, paddingHorizontal: 16, paddingVertical: 12, fontSize: 16},
  chip: {minHeight: 48, paddingHorizontal: 18, borderRadius: 24, borderWidth: 1, alignItems: 'center', justifyContent: 'center'},
});
