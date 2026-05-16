// src/api/httpClient.ts
import { API_CONFIG } from './config';
import { tokenStorage } from '../utils/tokenStorage';
import { ApiError } from '../types/api.types';

class HttpClient {
  private baseURL: string;
  private refreshInFlight: Promise<string | null> | null = null;

  constructor() {
    this.baseURL = API_CONFIG.BASE_URL;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${this.baseURL}${endpoint}`;

    const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData;
    const headers: Record<string, string> = {};

    if (!isFormData) {
      headers['Content-Type'] = 'application/json';
    }

    if (options.headers) {
      Object.assign(headers, options.headers as Record<string, string>);
    }

    const token = tokenStorage.getAccessToken();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    // Отделяем сетевые ошибки от HTTP-ошибок: только fetch() бросает "Ошибка сети"
    let response: Response;
    try {
      response = await fetch(url, { ...options, headers, credentials: 'include' });
    } catch (error) {
      console.error('Network error:', error);
      throw new Error('Ошибка сети. Проверьте подключение к интернету.');
    }

    // При 401 пробуем тихо обновить токен через HttpOnly cookie и повторить запрос
    if (response.status === 401 && tokenStorage.hasAccessToken()) {
      const newToken = await this.refreshToken();
      if (newToken) {
        headers['Authorization'] = `Bearer ${newToken}`;
        try {
          response = await fetch(url, { ...options, headers, credentials: 'include' });
        } catch (error) {
          console.error('Network error on retry:', error);
          throw new Error('Ошибка сети. Проверьте подключение к интернету.');
        }
      }
    }

    return this.handleResponse<T>(response);
  }

  private async handleResponse<T>(response: Response): Promise<T> {
    if (response.status === 204 || response.status === 205 || response.status === 304) {
      return {} as T;
    }

    if (!response.ok) {
      let errorMessage = 'Неизвестная ошибка сервера';
      try {
        const errorData: ApiError = await response.json();
        errorMessage = typeof errorData.detail === 'string'
          ? errorData.detail
          : JSON.stringify(errorData.detail);
      } catch {
        errorMessage = `Ошибка ${response.status}: ${response.statusText}`;
      }
      throw new Error(errorMessage);
    }

    const contentType = response.headers.get('content-type');
    if (!contentType || !contentType.includes('application/json')) {
      return {} as T;
    }

    try {
      const text = await response.text();
      if (!text) return {} as T;
      return JSON.parse(text);
    } catch (error) {
      console.error('JSON parse error:', error);
      return {} as T;
    }
  }

  /** Обновление access токена через HttpOnly cookie (refresh token не нужен в JS). */
  private async refreshToken(): Promise<string | null> {
    // Single-flight: если обновление уже запущено, переиспользуем его результат.
    if (this.refreshInFlight) {
      return this.refreshInFlight;
    }

    this.refreshInFlight = (async () => {
      try {
        const response = await fetch(`${this.baseURL}/api/v1/auth/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'include',
        });

        if (!response.ok) {
          tokenStorage.clearTokens();
          return null;
        }

        const data = await response.json();
        tokenStorage.setAccessToken(data.access_token);
        return data.access_token;
      } catch (error) {
        console.error('Token refresh error:', error);
        tokenStorage.clearTokens();
        return null;
      } finally {
        this.refreshInFlight = null;
      }
    })();

    return this.refreshInFlight;
  }

  /** Тихое восстановление сессии при старте приложения (использует HttpOnly cookie). */
  async silentRefresh(): Promise<string | null> {
    return this.refreshToken();
  }

  async get<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint, { method: 'GET' });
  }

  async post<T>(endpoint: string, data?: unknown): Promise<T> {
    return this.request<T>(endpoint, {
      method: 'POST',
      body: data ? JSON.stringify(data) : undefined,
    });
  }

  async postFormData<T>(endpoint: string, data: FormData): Promise<T> {
    return this.request<T>(endpoint, {
      method: 'POST',
      body: data,
    });
  }

  async put<T>(endpoint: string, data?: unknown): Promise<T> {
    return this.request<T>(endpoint, {
      method: 'PUT',
      body: data ? JSON.stringify(data) : undefined,
    });
  }

  async patch<T>(endpoint: string, data?: unknown): Promise<T> {
    return this.request<T>(endpoint, {
      method: 'PATCH',
      body: data ? JSON.stringify(data) : undefined,
    });
  }

  async delete<T>(endpoint: string): Promise<T> {
    return this.request<T>(endpoint, { method: 'DELETE' });
  }
}

export const httpClient = new HttpClient();
