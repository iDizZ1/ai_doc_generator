import { UserRole } from './auth.types';

export interface AdminUser {
  id: string;
  email: string;
  full_name: string | null;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface AdminActionResponse {
  message: string;
}
