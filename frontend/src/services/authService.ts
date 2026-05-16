// src/services/authService.ts
import { httpClient } from '../api/httpClient';
import { API_ENDPOINTS } from '../api/config';
import { LoginFormData, RegisterFormData } from '../types/auth.types';
import { LoginResponse, UserData } from '../types/api.types';
import { tokenStorage } from '../utils/tokenStorage';

export const authService = {
  /** Регистрация нового пользователя. */
  async register(data: RegisterFormData): Promise<UserData> {
    return httpClient.post<UserData>(API_ENDPOINTS.AUTH.REGISTER, {
      email: data.email,
      password: data.password,
      full_name: data.fullName,
    });
  },

  /**
   * Вход в систему.
   * Сервер возвращает access_token в теле ответа и устанавливает refresh_token
   * как HttpOnly cookie — JS-код к нему доступа не имеет.
   */
  async login(data: LoginFormData): Promise<LoginResponse> {
    const response = await httpClient.post<LoginResponse>(API_ENDPOINTS.AUTH.LOGIN, {
      email: data.email,
      password: data.password,
    });
    tokenStorage.setAccessToken(response.access_token);
    return response;
  },

  /**
   * Тихое (silent) восстановление сессии при старте приложения.
   * Использует HttpOnly cookie — тело запроса не нужно.
   * Возвращает true, если сессия восстановлена.
   */
  async silentRefresh(): Promise<boolean> {
    const token = await httpClient.silentRefresh();
    return token !== null;
  },

  /** Получение информации о текущем пользователе. */
  async getCurrentUser(): Promise<UserData> {
    return httpClient.get<UserData>(API_ENDPOINTS.AUTH.ME);
  },

  /**
   * Выход из системы.
   * Сервер отзывает все refresh-сессии и удаляет HttpOnly cookie.
   * Access token очищается из памяти на клиенте.
   */
  async logout(): Promise<void> {
    try {
      // Нет тела: сервер читает refresh из cookie и отзывает сессии
      await httpClient.post(API_ENDPOINTS.AUTH.LOGOUT);
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      tokenStorage.clearTokens();
      // Сигнал другим вкладкам браузера: сессия завершена
      localStorage.setItem('auth:logout', String(Date.now()));
      localStorage.removeItem('auth:logout');
    }
  },

  /** True, если access token есть в памяти. */
  isAuthenticated(): boolean {
    return tokenStorage.hasAccessToken();
  },
};
