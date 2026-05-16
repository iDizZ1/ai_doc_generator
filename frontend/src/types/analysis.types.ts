// src/types/analysis.types.ts
export interface Documentation {
  id: string;
  repository_id: string;
  title: string;
  summary: string;
  full_documentation: string;
  languages: Record<string, number>;
  files_analyzed: number;
  created_at: string;
  updated_at: string;
}

export interface AnalysisJob {
  id: string;
  repository_id: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  documentation?: Documentation;
}
