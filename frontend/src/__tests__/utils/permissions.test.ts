import { describe, it, expect } from 'vitest';
import { getUserRole, permissions } from '../../utils/permissions';

describe('getUserRole', () => {
  it('возвращает роль если передана', () => {
    expect(getUserRole('admin')).toBe('admin');
  });

  it('по умолчанию user', () => {
    expect(getUserRole(undefined)).toBe('user');
  });
});

describe('permissions', () => {
  it('canManageUsers — только admin', () => {
    expect(permissions.canManageUsers('admin')).toBe(true);
    expect(permissions.canManageUsers('user')).toBe(false);
    expect(permissions.canManageUsers(undefined)).toBe(false);
  });

  it('canDeleteAnyRepository — только admin', () => {
    expect(permissions.canDeleteAnyRepository('admin')).toBe(true);
    expect(permissions.canDeleteAnyRepository('user')).toBe(false);
  });

  it('canUseAnalysis — user и admin', () => {
    expect(permissions.canUseAnalysis('user')).toBe(true);
    expect(permissions.canUseAnalysis('admin')).toBe(true);
    expect(permissions.canUseAnalysis(undefined)).toBe(true);
  });

  it('canManageOwnRepositories — user и admin', () => {
    expect(permissions.canManageOwnRepositories('user')).toBe(true);
    expect(permissions.canManageOwnRepositories('admin')).toBe(true);
  });
});
