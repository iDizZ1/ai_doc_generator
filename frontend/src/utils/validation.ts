// src/utils/validation.ts
export const validateEmail = (email: string): string => {
  if (!email) {
    return 'Email обязателен';
  }
  
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(email)) {
    return 'Введите корректный email';
  }
  
  return '';
};

export const validatePassword = (password: string): string => {
  if (!password) {
    return 'Пароль обязателен';
  }
  
  if (password.length < 8) {
    return 'Пароль должен содержать минимум 8 символов';
  }
  
  return '';
};

export const validateConfirmPassword = (password: string, confirmPassword: string): string => {
  if (!confirmPassword) {
    return 'Подтвердите пароль';
  }
  
  if (password !== confirmPassword) {
    return 'Пароли не совпадают';
  }
  
  return '';
};

export const validateFullName = (fullName: string): string => {
  if (!fullName) {
    return 'Имя обязательно';
  }
  
  if (fullName.length < 2) {
    return 'Имя должно содержать минимум 2 символа';
  }
  
  return '';
};
