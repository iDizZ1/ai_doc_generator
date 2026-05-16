import { UserRole } from '../types/auth.types';

export const getUserRole = (role?: UserRole): UserRole => role ?? 'user';

export const permissions = {
  canManageUsers: (role?: UserRole): boolean => getUserRole(role) === 'admin',
  canDeleteAnyRepository: (role?: UserRole): boolean => getUserRole(role) === 'admin',
  canUseAnalysis: (role?: UserRole): boolean => {
    const resolved = getUserRole(role);
    return resolved === 'user' || resolved === 'admin';
  },
  canManageOwnRepositories: (role?: UserRole): boolean => {
    const resolved = getUserRole(role);
    return resolved === 'user' || resolved === 'admin';
  },
};
