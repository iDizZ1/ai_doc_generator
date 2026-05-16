import { describe, it, expect, beforeEach } from 'vitest';
import { tokenStorage } from '../../utils/tokenStorage';

describe('tokenStorage', () => {
  beforeEach(() => {
    tokenStorage.clearTokens();
  });

  it('изначально нет токена', () => {
    expect(tokenStorage.getAccessToken()).toBeNull();
    expect(tokenStorage.hasAccessToken()).toBe(false);
  });

  it('set/get токена', () => {
    tokenStorage.setAccessToken('my-token');
    expect(tokenStorage.getAccessToken()).toBe('my-token');
    expect(tokenStorage.hasAccessToken()).toBe(true);
  });

  it('clearTokens', () => {
    tokenStorage.setAccessToken('my-token');
    tokenStorage.clearTokens();
    expect(tokenStorage.getAccessToken()).toBeNull();
    expect(tokenStorage.hasAccessToken()).toBe(false);
  });
});
