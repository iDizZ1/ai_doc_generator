// src/types/repository.types.ts
export interface Repository {
  id: string;
  user_id: string;
  name: string;
  url: string;
  description: string | null;
  language: string | null;
  documentation_status?: 'pending' | 'processing' | 'completed' | 'failed';
  last_analyzed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface RepositoryCreate {
  name: string;
  url: string;
  description?: string;
  language?: string;
}

export interface RepositoryListResponse {
  repositories: Repository[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface RepositoryFilters {
  page: number;
  pageSize: number;
  search?: string;
  language?: string;
  sortBy: 'created_at' | 'updated_at' | 'name' | 'language';
  sortOrder: 'asc' | 'desc';
}
