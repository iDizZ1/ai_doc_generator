// src/api/config.ts
/** Пустая строка = тот же origin (прокси Nginx). Иначе полный URL API. */
const viteApi = import.meta.env.VITE_API_URL as string | undefined;
export const API_CONFIG = {
  BASE_URL: viteApi !== undefined ? viteApi : 'http://localhost:8000',
  API_V1: '/api/v1',
  TIMEOUT: 30000,
};

export const API_ENDPOINTS = {
  API_V1: '/api/v1',
  AUTH: {
    REGISTER: `${API_CONFIG.API_V1}/auth/register`,
    LOGIN: `${API_CONFIG.API_V1}/auth/login`,
    REFRESH: `${API_CONFIG.API_V1}/auth/refresh`,
    ME: `${API_CONFIG.API_V1}/auth/me`,
    LOGOUT: `${API_CONFIG.API_V1}/auth/logout`,
  },
  REPOSITORIES: {
    LIST: `${API_CONFIG.API_V1}/repositories/`,
    CREATE: `${API_CONFIG.API_V1}/repositories/`,
    DETAIL: (id: string) => `${API_CONFIG.API_V1}/repositories/${id}`,
    UPDATE: (id: string) => `${API_CONFIG.API_V1}/repositories/${id}`,
    DELETE: (id: string) => `${API_CONFIG.API_V1}/repositories/${id}`,
    FILES: {
      LIST: (repositoryId: string) => `${API_CONFIG.API_V1}/repositories/${repositoryId}/files`,
      UPLOAD: (repositoryId: string) => `${API_CONFIG.API_V1}/repositories/${repositoryId}/files`,
      DOWNLOAD: (repositoryId: string, fileId: string) =>
        `${API_CONFIG.API_V1}/repositories/${repositoryId}/files/${fileId}/download`,
      DELETE: (repositoryId: string, fileId: string) =>
        `${API_CONFIG.API_V1}/repositories/${repositoryId}/files/${fileId}`,
    },
  },
  ADMIN: {
    USERS: `${API_CONFIG.API_V1}/admin/users`,
    USER_ROLE: (id: string) => `${API_CONFIG.API_V1}/admin/users/${id}/role`,
    USER_ACTIVATION: (id: string) => `${API_CONFIG.API_V1}/admin/users/${id}/activation`,
    DELETE_REPOSITORY: (id: string) => `${API_CONFIG.API_V1}/admin/repositories/${id}`,
  },
  GITHUB: {
    REPO_STATS: (owner: string, repo: string) =>
      `${API_CONFIG.API_V1}/github/repo-stats?owner=${encodeURIComponent(owner)}&repo=${encodeURIComponent(repo)}`,
  },
};
