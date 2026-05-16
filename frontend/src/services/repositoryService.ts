// src/services/repositoryService.ts
import { httpClient } from '../api/httpClient';
import { API_ENDPOINTS } from '../api/config';
import {
  Repository,
  RepositoryCreate,
  RepositoryFilters,
  RepositoryListResponse,
} from '../types/repository.types';

export const repositoryService = {
  /**
   * Получение списка репозиториев
   */
  async getRepositories(filters: RepositoryFilters): Promise<RepositoryListResponse> {
    const params = new URLSearchParams({
      page: String(filters.page),
      page_size: String(filters.pageSize),
      sort_by: filters.sortBy,
      sort_order: filters.sortOrder,
    });

    if (filters.search?.trim()) {
      params.set('search', filters.search.trim());
    }
    if (filters.language?.trim()) {
      params.set('language', filters.language.trim());
    }

    const url = `${API_ENDPOINTS.REPOSITORIES.LIST}?${params.toString()}`;
    return httpClient.get<RepositoryListResponse>(url);
  },

  /**
   * Получение одного репозитория
   */
  async getRepository(id: string): Promise<Repository> {
    return httpClient.get<Repository>(API_ENDPOINTS.REPOSITORIES.DETAIL(id));
  },

  /**
   * Создание репозитория
   */
  async createRepository(data: RepositoryCreate): Promise<Repository> {
    return httpClient.post<Repository>(API_ENDPOINTS.REPOSITORIES.CREATE, data);
  },

  async updateRepository(id: string, data: Partial<RepositoryCreate>): Promise<Repository> {
    return httpClient.put<Repository>(API_ENDPOINTS.REPOSITORIES.UPDATE(id), data);
  },

  /**
   * Удаление репозитория
   */
  async deleteRepository(id: string): Promise<void> {
    return httpClient.delete<void>(API_ENDPOINTS.REPOSITORIES.DELETE(id));
  },
};
