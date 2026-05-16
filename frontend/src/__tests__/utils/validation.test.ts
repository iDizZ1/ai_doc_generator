import { describe, it, expect } from 'vitest';
import {
  validateEmail,
  validatePassword,
  validateConfirmPassword,
  validateFullName,
} from '../../utils/validation';

describe('validateEmail', () => {
  it('пустая строка — ошибка', () => {
    expect(validateEmail('')).toBe('Email обязателен');
  });

  it('невалидный формат', () => {
    expect(validateEmail('not-email')).toBe('Введите корректный email');
  });

  it('валидный email', () => {
    expect(validateEmail('user@example.com')).toBe('');
  });
});

describe('validatePassword', () => {
  it('пустая строка', () => {
    expect(validatePassword('')).toBe('Пароль обязателен');
  });

  it('короткий пароль', () => {
    expect(validatePassword('1234567')).toBe('Пароль должен содержать минимум 8 символов');
  });

  it('валидный пароль', () => {
    expect(validatePassword('password123')).toBe('');
  });
});

describe('validateConfirmPassword', () => {
  it('пустая строка', () => {
    expect(validateConfirmPassword('pass', '')).toBe('Подтвердите пароль');
  });

  it('несовпадение', () => {
    expect(validateConfirmPassword('pass1234', 'different')).toBe('Пароли не совпадают');
  });

  it('совпадение', () => {
    expect(validateConfirmPassword('pass1234', 'pass1234')).toBe('');
  });
});

describe('validateFullName', () => {
  it('пустая строка', () => {
    expect(validateFullName('')).toBe('Имя обязательно');
  });

  it('слишком короткое', () => {
    expect(validateFullName('А')).toBe('Имя должно содержать минимум 2 символа');
  });

  it('валидное', () => {
    expect(validateFullName('Иван')).toBe('');
  });
});
