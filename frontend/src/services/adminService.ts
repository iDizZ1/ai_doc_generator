import { API_ENDPOINTS } from '../api/config';
import { httpClient } from '../api/httpClient';
import { UserRole } from '../types/auth.types';
import { AdminActionResponse, AdminUser } from '../types/admin.types';

export const adminService = {
  async listUsers(): Promise<AdminUser[]> {
    return httpClient.get<AdminUser[]>(API_ENDPOINTS.ADMIN.USERS);
  },

  async updateUserRole(userId: string, role: UserRole): Promise<AdminUser> {
    return httpClient.patch<AdminUser>(API_ENDPOINTS.ADMIN.USER_ROLE(userId), { role });
  },

  async setUserActive(userId: string, is_active: boolean): Promise<AdminUser> {
    return httpClient.patch<AdminUser>(API_ENDPOINTS.ADMIN.USER_ACTIVATION(userId), { is_active });
  },

  async deleteAnyRepository(repositoryId: string): Promise<AdminActionResponse> {
    return httpClient.delete<AdminActionResponse>(API_ENDPOINTS.ADMIN.DELETE_REPOSITORY(repositoryId));
  },
};
