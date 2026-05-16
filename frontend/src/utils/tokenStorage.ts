// src/utils/tokenStorage.ts
//
// Стратегия хранения:
//   access_token  — только в памяти JS (сбрасывается при закрытии вкладки / перезагрузке)
//   refresh_token — HttpOnly cookie, устанавливается и управляется сервером; JS его не видит

let _accessToken: string | null = null;

export const tokenStorage = {
  /** Сохранить access token (вызывается после логина / ротации). */
  setAccessToken(token: string): void {
    _accessToken = token;
  },

  /** Получить текущий access token из памяти. */
  getAccessToken(): string | null {
    return _accessToken;
  },

  /** Очистить access token из памяти (logout / истек refresh). */
  clearTokens(): void {
    _accessToken = null;
  },

  /** True, если есть живой access token в памяти. */
  hasAccessToken(): boolean {
    return _accessToken !== null;
  },
};
