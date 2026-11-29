import React, { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, Linking, Pressable, ScrollView, Switch, Text, TextInput, useColorScheme, View } from 'react-native';
import { DarkTheme, DefaultTheme, ThemeProvider as NavigationTheme, useFocusEffect, useLocalSearchParams, useRouter } from 'expo-router';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import Ionicons from '@expo/vector-icons/Ionicons';
import { StatusBar } from 'expo-status-bar';
import { useFonts } from 'expo-font';
import { Fraunces_600SemiBold } from '@expo-google-fonts/fraunces/600SemiBold';
import * as api from './api';
import type { Job, Species } from './types';
import { AudioButton, Button, clock, Copy, dark, Heading, light, message, Notice, OriginalAudio, Page, s, Theme, usePalette } from './ui';

const eventNames: Record<string, string> = {Bird: 'Ave', 'Bird vocalization, bird call, bird song': 'Vocalização de ave',
  'Chirp, tweet': 'Canto curto de ave', Speech: 'Fala', Silence: 'Silêncio', Music: 'Música', Dog: 'Cão', Bark: 'Latido',
  Cat: 'Gato', Meow: 'Miado', Frog: 'Sapo ou rã', Croak: 'Coaxar', Cricket: 'Grilo', Insect: 'Inseto', Wind: 'Vento', Rain: 'Chuva'};

export function Home() {
  const router = useRouter();
  const p = usePalette(); const [status, setStatus] = useState('');
  useFocusEffect(useCallback(() => {
    let active = true;
    api.health().then(h => { if (active) setStatus(h.model_ready ? '' : 'O servidor está disponível, mas o modelo ainda precisa ser instalado.'); })
      .catch(() => { if (active) setStatus('Servidor indisponível. Confira o endereço em Configurações.'); });
    return () => { active = false; };
  }, []));
  return <SafeAreaView edges={['top']} style={{flex: 1, backgroundColor: p.bg}}><Page>
    <View style={s.brand}><Ionicons name="leaf-outline" size={25} color={p.accent}/><Text style={[s.wordmark, {color: p.ink}]}>escuta</Text></View>
    <Heading>Quem está{ '\n' }cantando por aí?</Heading>
    <Copy muted style={{marginTop: 14, maxWidth: 340}}>Dê atenção aos sons ao seu redor. Cada encontro começa com uma escuta.</Copy>
    <View style={s.listenArea}><View style={[s.outerRing, {borderColor: p.line}]}><View style={[s.innerRing, {borderColor: p.line}]}>
      <Pressable testID="start-recording" accessibilityLabel="Gravar som de um animal" accessibilityRole="button"
        onPress={() => router.push('/Record')} style={({pressed}) => [s.recordButton, {backgroundColor: p.accent, opacity: pressed ? 0.8 : 1}]}>
        <Ionicons name="mic-outline" size={52} color={p.onAccent}/></Pressable>
    </View></View><Copy style={{fontSize: 19, fontWeight: '600', marginTop: 8}}>Toque para escutar</Copy>
      <Copy muted>Até 60 segundos de descoberta</Copy></View>
    <Button secondary title="Enviar um arquivo de áudio" icon="cloud-upload-outline" onPress={() => router.push('/Record')}/>
    <Notice text={status}/><View style={[s.fieldNote, {borderTopColor: p.line}]}><Ionicons name="ear-outline" size={25} color={p.accent}/>
      <View style={{flex: 1, gap: 6}}><Copy style={{fontWeight: '600'}}>Aproxime-se do som, com cuidado.</Copy>
        <Copy muted>Fique em silêncio e evite o vento no microfone. Observe sem perturbar os animais.</Copy></View></View>
    <Copy muted style={s.caption}>Uma pista sonora pode revelar um grupo de animais. A espécie só aparece quando houver evidência suficiente.</Copy>
  </Page></SafeAreaView>;
}

export function ResultScreen() {
  const {id} = useLocalSearchParams<{id: string}>();
  const p = usePalette(); const [job, setJob] = useState<Job | null>(null); const [error, setError] = useState(''); const [retry, setRetry] = useState(0);
  useEffect(() => {
    let live = true; let timer: ReturnType<typeof setTimeout>; let attempts = 0;
    async function poll() {
      try {
        const value = await api.getJob(id); if (!live) return; setJob(value); setError(''); attempts++;
        if (['queued', 'processing'].includes(value.state)) {
          if (attempts >= 120) setError('A análise está demorando. Consulte novamente pelo histórico.');
          else timer = setTimeout(poll, 2500);
        }
      } catch (e) { if (live) setError(message(e)); }
    }
    void poll(); return () => { live = false; clearTimeout(timer); };
  }, [id, retry]);
  const result = job?.result;
  return <Page><Notice text={error}/>{error ? <Button secondary title="Consultar novamente" onPress={() => setRetry(v => v + 1)}/> : null}
    {!job || ['queued', 'processing'].includes(job.state) ? <View style={s.processing}>
      <ActivityIndicator size="large" color={p.accent}/><Heading>Ouvindo com atenção.</Heading>
      <Copy muted>{job?.stage || 'Consultando análise'}</Copy><Copy muted style={s.caption}>O resultado aparece assim que o processamento terminar.</Copy>
    </View> : job.state === 'failed' ? <><Heading>Não foi possível analisar.</Heading><Notice text={job.error || 'Envie o áudio novamente.'}/></> : result ? <>
      <View style={[s.resultMark, {backgroundColor: p.soft}]}><Ionicons name={result.outcome === 'unknown' ? 'help-outline' : 'leaf-outline'} color={p.accent} size={32}/></View>
      <Heading>{result.outcome === 'unknown' ? 'Um som ainda desconhecido.' : result.groups.join(' e ')}</Heading>
      <Copy style={{marginTop: 10, fontWeight: '600'}}>{result.outcome === 'unknown' ? 'Não identificado' : 'Identificação parcial'}</Copy>
      <Copy muted style={{marginTop: 8}}>{result.notice}</Copy><View style={{marginVertical: 24}}><OriginalAudio recordingId={job.recording_id}/></View>
      {result.segments.map((segment, index) => <View key={index} style={[s.segment, {borderTopColor: p.line}]}>
        <View style={s.row}><Copy style={{fontWeight: '700'}}>{clock(segment.start)} a {clock(segment.end)}</Copy><Copy muted>{segment.group || 'Sem identificação'}</Copy></View>
        <OriginalAudio recordingId={job.recording_id} start={segment.start} end={segment.end}/>
        <Copy style={{fontWeight: '600', marginTop: 12}}>Eventos acústicos sugeridos</Copy>
        {segment.events.slice(0, 3).map(event => <Copy key={event.label} muted>{eventNames[event.label] || event.label}</Copy>)}
        {segment.species_hypotheses?.length ? <><Copy style={{fontWeight: '600', marginTop: 16}}>Hipóteses de aves</Copy>
          <Copy muted style={s.caption}>Sugeridas pelo modelo Perch. Ainda sem validação independente; a espécie não está confirmada.</Copy>
          {segment.species_hypotheses.map(hypothesis => <Copy key={hypothesis.model_label} style={{fontStyle: 'italic'}}>{hypothesis.scientific_name}</Copy>)}
        </> : null}
        {segment.candidates.length ? <><Copy style={{fontWeight: '600', marginTop: 16}}>Referências sonoras semelhantes</Copy>
          <Copy muted style={s.caption}>São pistas de comparação. A semelhança não confirma a espécie.</Copy>
          {segment.candidates.map(candidate => <View key={candidate.reference_id} style={{gap: 8, paddingVertical: 12}}>
            <Copy>{candidate.common_name || candidate.scientific_name}</Copy><Copy muted style={{fontStyle: 'italic'}}>{candidate.scientific_name}</Copy>
            <AudioButton source={{uri: `${api.apiUrl()}/api/v1/references/${candidate.reference_id}/audio`}} title="Ouvir referência"/>
            <Copy muted style={s.caption}>{candidate.author} · {candidate.license}</Copy>
            <Button secondary title="Ver fonte e atribuição" icon="open-outline" onPress={() => void Linking.openURL(candidate.original_url)}/>
          </View>)}</> : null}
      </View>)}
      {!result.segments.length ? <Copy muted>Não foram encontrados trechos sonoros acima do limite de silêncio. Aproxime o microfone e tente outra gravação.</Copy> : null}
      <Copy muted style={[s.caption, {marginTop: 20}]}>Análise: {result.model || 'detector de silêncio'} · {result.latency_seconds.toFixed(2)} s. Confiança numérica indisponível sem validação independente.</Copy>
    </> : null}</Page>;
}

export function History() {
  const router = useRouter();
  const p = usePalette(); const [jobs, setJobs] = useState<Job[]>([]); const [loading, setLoading] = useState(true);
  const [error, setError] = useState(''); const [confirm, setConfirm] = useState<string | null>(null);
  const load = useCallback(async () => { setLoading(true); try { setJobs(await api.getHistory()); setError(''); } catch (e) { setError(message(e)); } finally { setLoading(false); } }, []);
  useFocusEffect(useCallback(() => { void load(); }, [load]));
  async function remove(id: string) { try { await api.deleteJob(id); setJobs(rows => rows.filter(j => j.id !== id)); setConfirm(null); } catch (e) { setError(message(e)); } }
  return <Page><Heading>Seus encontros.</Heading><Copy muted style={{marginTop: 12}}>Revisite o que você ouviu e as pistas que encontrou.</Copy><Notice text={error}/>
    <View style={{marginVertical: 20}}><Button secondary title="Atualizar histórico" icon="refresh-outline" onPress={() => void load()} busy={loading}/></View>
    {!loading && !jobs.length ? <View style={s.empty}><Ionicons name="albums-outline" size={38} color={p.accent}/><Copy style={{fontWeight: '600'}}>Sua primeira escuta fica aqui.</Copy><Copy muted>Grave ou envie um som para começar seu histórico.</Copy></View> : null}
    {jobs.map(job => <View key={job.id} style={[s.listItem, {borderBottomColor: p.line}]}>
      <Pressable accessibilityRole="button" onPress={() => router.push({pathname: '/Result', params: {id: job.id}})} style={{gap: 7, paddingVertical: 10}}>
        <Copy style={{fontWeight: '700'}}>{job.result?.groups.join(', ') || (job.state === 'completed' ? 'Som não identificado' : job.stage)}</Copy>
        <Copy muted>{job.filename} · {clock(job.duration)}</Copy><Copy muted style={s.caption}>{new Date(job.created_at).toLocaleString('pt-BR')}</Copy></Pressable>
      {confirm === job.id ? <><Copy>Excluir esta análise e o áudio associado?</Copy><Button title="Confirmar exclusão" destructive onPress={() => void remove(job.id)}/><Button secondary title="Manter registro" onPress={() => setConfirm(null)}/></> :
        <Button secondary title="Excluir gravação" icon="trash-outline" disabled={['queued', 'processing'].includes(job.state)} onPress={() => setConfirm(job.id)}/>}
    </View>)}
  </Page>;
}

export function Explore() {
  const router = useRouter();
  const p = usePalette(); const [rows, setRows] = useState<Species[]>([]); const [q, setQ] = useState(''); const [group, setGroup] = useState('');
  const [region, setRegion] = useState(''); const [audioOnly, setAudioOnly] = useState(false); const [error, setError] = useState(''); const [loading, setLoading] = useState(true);
  useEffect(() => {
    let active = true;
    const timer = setTimeout(() => {
      setLoading(true); api.getSpecies(`q=${encodeURIComponent(q)}&group=${encodeURIComponent(group)}&region=${encodeURIComponent(region)}&has_audio=${audioOnly}`)
        .then(data => { if (active) { setRows(data); setError(''); } }).catch(e => { if (active) setError(message(e)); }).finally(() => { if (active) setLoading(false); });
    }, 300); return () => { active = false; clearTimeout(timer); };
  }, [q, group, region, audioOnly]);
  return <Page><Heading>Um mundo para ouvir.</Heading><Copy muted style={{marginTop: 12, marginBottom: 24}}>Conheça as espécies com referências no catálogo. Referência disponível não significa reconhecimento validado.</Copy>
    <TextInput accessibilityLabel="Buscar por nome popular ou científico" placeholder="Nome popular ou científico" placeholderTextColor={p.muted} value={q} onChangeText={setQ}
      style={[s.input, {backgroundColor: p.surface, color: p.ink, borderColor: p.line}]}/>
    <TextInput accessibilityLabel="Filtrar por região" placeholder="Região, por exemplo Brasil" placeholderTextColor={p.muted} value={region} onChangeText={setRegion}
      style={[s.input, {backgroundColor: p.surface, color: p.ink, borderColor: p.line, marginTop: 10}]}/>
    <ScrollView horizontal contentContainerStyle={{gap: 8, paddingVertical: 16}} showsHorizontalScrollIndicator={false}>
      {['', 'Aves', 'Anfíbios', 'Insetos', 'Mamíferos terrestres', 'Mamíferos marinhos'].map(value => <Pressable accessibilityRole="button" accessibilityState={{selected: group === value}}
        key={value} onPress={() => setGroup(value)} style={[s.chip, {backgroundColor: group === value ? p.accent : p.surface, borderColor: p.line}]}>
        <Text style={{color: group === value ? p.onAccent : p.ink, fontSize: 15}}>{value || 'Todos'}</Text></Pressable>)}
    </ScrollView><View style={s.row}><Copy>Apenas com áudio disponível</Copy><Switch accessibilityLabel="Apenas espécies com áudio" value={audioOnly} onValueChange={setAudioOnly}/></View>
    <Notice text={error}/>{loading ? <ActivityIndicator color={p.accent} style={{margin: 30}}/> : !rows.length ?
      <View style={s.empty}><Copy>Nenhuma espécie encontrada.</Copy><Copy muted>Tente outro nome ou remova os filtros.</Copy></View> : rows.map(species =>
      <Pressable accessibilityRole="button" key={species.id} onPress={() => router.push({pathname: '/Species', params: {id: species.id}})} style={[s.listItem, {borderBottomColor: p.line}]}>
        <View style={s.row}><View style={{flex: 1, gap: 7}}><Copy style={{fontWeight: '700'}}>{species.common_name || species.scientific_name}</Copy>
          <Copy muted style={{fontStyle: 'italic'}}>{species.scientific_name}</Copy><Copy muted style={s.caption}>{species.group} · {species.reference_count} referência(s) com áudio</Copy>
        </View><Ionicons name="chevron-forward" color={p.accent} size={22}/></View></Pressable>)}
  </Page>;
}

export function SpeciesScreen() {
  const {id} = useLocalSearchParams<{id: string}>();
  const [species, setSpecies] = useState<Species | null>(null);
  const [error, setError] = useState('');
  useEffect(() => { let live = true; api.getSpeciesById(id).then(row => {if (live) setSpecies(row);}).catch(e => {if (live) setError(message(e));}); return () => {live = false;}; }, [id]);
  if (!species) return <Page><Notice text={error}/>{!error ? <ActivityIndicator/> : null}</Page>;
  return <Page><Heading>{species.common_name || species.scientific_name}</Heading><Copy style={{fontStyle: 'italic', marginTop: 12}}>{species.scientific_name}</Copy>
    <Copy muted style={{marginTop: 8}}>{species.group}{species.region ? ` · ${species.region}` : ''}</Copy>
    <Notice text={species.validated ? 'Consulte a avaliação para conhecer os limites de identificação.' : 'Esta espécie possui referências no catálogo. Seu reconhecimento automático ainda não foi validado.'}/>
    {species.habitat ? <Copy>{species.habitat}</Copy> : null}
    <Button secondary title="Consultar taxonomia no GBIF" icon="open-outline" onPress={() => void Linking.openURL(species.taxonomy_url)}/>
    {species.references.map(reference => <View key={reference.id} style={s.segment}><Copy style={{fontWeight: '600'}}>Gravação de {reference.author}</Copy><Copy muted>{reference.source} · {reference.license}</Copy>
      {reference.audio_available ? <AudioButton source={{uri: `${api.apiUrl()}/api/v1/references/${reference.id}/audio`}} title="Ouvir referência"/> : null}
      <Button secondary title="Abrir gravação original" onPress={() => void Linking.openURL(reference.original_url)}/><Button secondary title="Consultar licença" onPress={() => void Linking.openURL(reference.license_url)}/>
    </View>)}
  </Page>;
}

export function SettingsScreen() {
  const p = usePalette(); const [url, setUrl] = useState(api.apiUrl()); const [notice, setNotice] = useState(''); const [busy, setBusy] = useState(false); const [confirm, setConfirm] = useState(false);
  const [server, setServer] = useState<Awaited<ReturnType<typeof api.health>> | null>(null);
  async function check() { setBusy(true); try { const data = await api.health(); setServer(data); setNotice(data.model_ready ? 'Servidor conectado e modelo disponível.' : 'Servidor conectado. Modelo ainda não instalado.'); } catch (e) { setNotice(message(e)); } finally { setBusy(false); } }
  async function save() { setBusy(true); try { await api.setApiUrl(url); setNotice('Endereço salvo. Os dados da sessão anterior permanecem até o fim da retenção.'); setServer(null); } catch (e) { setNotice(message(e)); } finally { setBusy(false); } }
  return <Page><Heading>Seu espaço de escuta.</Heading><Copy style={{marginTop: 24, fontWeight: '700'}}>Conexão com o servidor</Copy>
    <Copy muted style={{marginVertical: 10}}>No celular, use o endereço IP do computador na mesma rede Wi-Fi.</Copy>
    <TextInput accessibilityLabel="Endereço do servidor" value={url} onChangeText={setUrl} autoCapitalize="none" autoCorrect={false} keyboardType="url"
      style={[s.input, {borderColor: p.line, color: p.ink, backgroundColor: p.surface, marginBottom: 10}]}/>
    <Button title="Salvar endereço" onPress={() => void save()} busy={busy}/><Button secondary title="Verificar conexão" onPress={() => void check()} disabled={busy}/><Notice text={notice}/>
    <View style={[s.segment, {borderTopColor: p.line}]}><Copy style={{fontWeight: '700'}}>Áudio e privacidade</Copy>
      <Copy muted>O microfone só grava quando você inicia. Nenhuma localização é coletada. Cada envio exige sua permissão.</Copy>
      <Copy muted>Os áudios e as análises ficam no servidor por {server?.retention_days ?? 7} dias por padrão. A exclusão remove ambos. Gravações pessoais não entram no treinamento.</Copy>
      <Copy muted>A sessão é anônima. No celular, a chave fica no armazenamento seguro. Na prévia web, encerrar a sessão do navegador perde o acesso ao histórico.</Copy>
      {confirm ? <><Notice text="Esta ação apaga os áudios, resultados e a sessão atual no servidor. Não pode ser desfeita."/>
        <Button title="Apagar todos os meus dados" destructive onPress={() => {setBusy(true); api.deleteSession().then(() => {setConfirm(false); setNotice('Seus dados foram apagados.');}).catch(e => setNotice(message(e))).finally(() => setBusy(false));}} busy={busy}/>
        <Button secondary title="Manter meus dados" onPress={() => setConfirm(false)}/></> : <Button secondary title="Excluir meus dados" icon="trash-outline" onPress={() => setConfirm(true)}/>}
    </View><Copy muted style={s.caption}>Escuta 0.1 · Ferramenta de exploração da biodiversidade. A cobertura precisa de validação com gravações independentes.</Copy>
  </Page>;
}

export function Providers({children}: {children: React.ReactNode}) {
  const scheme = useColorScheme(); const p = scheme === 'dark' ? dark : light;
  const [fonts] = useFonts({Fraunces_600SemiBold}); const [ready, setReady] = useState(false); const [error, setError] = useState('');
  useEffect(() => { api.initialize().then(() => setReady(true)).catch(e => setError(message(e))); }, []);
  const navTheme = scheme === 'dark' ? DarkTheme : DefaultTheme;
  return <SafeAreaProvider><Theme.Provider value={p}><StatusBar style={scheme === 'dark' ? 'light' : 'dark'}/>
    {!ready || !fonts ? <SafeAreaView style={[s.processing, {backgroundColor: p.bg}]}><ActivityIndicator color={p.accent}/><Notice text={error}/></SafeAreaView> :
      <NavigationTheme value={{...navTheme, colors: {...navTheme.colors, background: p.bg, card: p.surface, text: p.ink, primary: p.accent, border: p.line}}}>{children}</NavigationTheme>}
  </Theme.Provider></SafeAreaProvider>;
}
