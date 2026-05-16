import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import Login from '../../pages/Login';

const mockLogin = vi.fn();
const mockUseAuth = vi.fn();

vi.mock('../../contexts/AuthContext', () => ({
  useAuth: () => mockUseAuth(),
}));

vi.mock('../../hooks/useSEO', () => ({
  useSEO: () => {},
}));

describe('Login', () => {
  beforeEach(() => {
    mockUseAuth.mockReturnValue({ login: mockLogin });
    mockLogin.mockReset();
  });

  it('рендерит форму входа', () => {
    render(
      <MemoryRouter>
        <Login />
      </MemoryRouter>
    );
    expect(screen.getByText('Вход в систему')).toBeInTheDocument();
    expect(screen.getByLabelText('Email')).toBeInTheDocument();
    expect(screen.getByLabelText('Пароль')).toBeInTheDocument();
  });

  it('показывает ошибку при пустых полях', async () => {
    render(
      <MemoryRouter>
        <Login />
      </MemoryRouter>
    );
    await userEvent.click(screen.getByRole('button', { name: /Войти/i }));
    expect(screen.getAllByText(/обязател/i).length).toBeGreaterThanOrEqual(1);
  });

  it('вызывает login при валидных данных', async () => {
    mockLogin.mockResolvedValue(undefined);
    render(
      <MemoryRouter>
        <Login />
      </MemoryRouter>
    );
    await userEvent.type(screen.getByLabelText('Email'), 'user@example.com');
    await userEvent.type(screen.getByLabelText('Пароль'), 'password123');
    await userEvent.click(screen.getByRole('button', { name: /Войти/i }));
    expect(mockLogin).toHaveBeenCalledWith('user@example.com', 'password123');
  });

  it('отображает ссылку на регистрацию', () => {
    render(
      <MemoryRouter>
        <Login />
      </MemoryRouter>
    );
    expect(screen.getByText('Зарегистрироваться')).toBeInTheDocument();
  });
});
