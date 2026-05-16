import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import Register from '../../pages/Register';

vi.mock('../../contexts/AuthContext', () => ({
  useAuth: () => ({}),
}));

vi.mock('../../hooks/useSEO', () => ({
  useSEO: () => {},
}));

vi.mock('../../services/authService', () => ({
  authService: {
    register: vi.fn().mockResolvedValue({}),
  },
}));

describe('Register', () => {
  it('рендерит форму регистрации', () => {
    render(
      <MemoryRouter>
        <Register />
      </MemoryRouter>
    );
    expect(screen.getByText('Регистрация')).toBeInTheDocument();
    expect(screen.getByLabelText(/Полное имя/i)).toBeInTheDocument();
    expect(screen.getByLabelText('Email')).toBeInTheDocument();
  });

  it('показывает ошибку при коротком пароле', async () => {
    render(
      <MemoryRouter>
        <Register />
      </MemoryRouter>
    );
    await userEvent.type(screen.getByLabelText('Пароль'), '123');
    await userEvent.click(screen.getByRole('button', { name: /Зарегистрироваться/i }));
    expect(screen.getByText(/минимум 8 символов/i)).toBeInTheDocument();
  });

  it('показывает ошибку при несовпадении паролей', async () => {
    render(
      <MemoryRouter>
        <Register />
      </MemoryRouter>
    );
    await userEvent.type(screen.getByLabelText('Пароль'), 'password123');
    await userEvent.type(screen.getByLabelText(/Подтвердите пароль/i), 'different1');
    await userEvent.click(screen.getByRole('button', { name: /Зарегистрироваться/i }));
    expect(screen.getByText(/не совпадают/i)).toBeInTheDocument();
  });
});
