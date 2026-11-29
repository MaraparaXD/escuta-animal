export type Reference = {
  id: string; author: string; source: string; license: string; license_url: string;
  original_url: string; audio_available: boolean; indexed: boolean;
};
export type Species = {
  id: string; scientific_name: string; common_name: string | null; group: string;
  region: string | null; habitat: string | null; taxonomy_url: string;
  validated: boolean; reference_count: number; references: Reference[];
};
export type Candidate = {
  reference_id: string; species_id: string; scientific_name: string;
  common_name: string | null; similarity: number; author: string; license: string;
  license_url: string; original_url: string;
};
export type Segment = {
  start: number; end: number; outcome: 'unknown' | 'partial' | 'probable';
  group: string | null; confidence: number | null;
  events: {label: string; raw_score: number}[]; candidates: Candidate[];
  species_hypotheses: {scientific_name: string; model_label: string; raw_logit: number; validated: boolean}[];
};
export type Job = {
  id: string; recording_id: string; filename: string; duration: number;
  state: 'queued' | 'processing' | 'completed' | 'failed'; stage: string;
  error: string | null; created_at: string;
  result: {outcome: 'unknown' | 'partial' | 'probable'; groups: string[]; segments: Segment[];
    confidence: number | null; model: string | null; notice: string; latency_seconds: number} | null;
};
export type AudioFile = {uri: string; name: string; mimeType: string; size?: number; file?: File};
