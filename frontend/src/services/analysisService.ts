// src/services/analysisService.ts
import { httpClient } from '../api/httpClient';
import { API_ENDPOINTS } from '../api/config';
import { AnalysisJob, Documentation } from '../types/analysis.types';

export const analysisService = {
  async startAnalysis(repositoryId: string): Promise<AnalysisJob> {
    return httpClient.post<AnalysisJob>(
      `${API_ENDPOINTS.API_V1}/analysis/analyze`,
      { repository_id: repositoryId }
    );
  },

  async getAnalysisStatus(jobId: string): Promise<AnalysisJob> {
    return httpClient.get<AnalysisJob>(
      `${API_ENDPOINTS.API_V1}/analysis/analyze/${jobId}`
    );
  },

  async getDocumentation(repositoryId: string): Promise<Documentation> {
    return httpClient.get<Documentation>(
      `${API_ENDPOINTS.API_V1}/analysis/documentation/${repositoryId}`
    );
  },

  async checkOllama(): Promise<{ ollama_available: boolean; model: string }> {
    return httpClient.get('/health/ollama');
  },
};
