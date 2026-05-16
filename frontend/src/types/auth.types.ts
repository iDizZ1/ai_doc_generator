// src/types/auth.types.ts
export interface LoginFormData {
  email: string;
  password: string;
}

export type UserRole = 'user' | 'admin';

export interface RegisterFormData {
  email: string;
  password: string;
  confirmPassword: string;
  fullName: string;
}

export interface FormErrors {
  [key: string]: string;
}
