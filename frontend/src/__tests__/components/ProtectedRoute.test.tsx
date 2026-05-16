import { describe, it, expect, vi } from 'vitest';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import ProtectedRoute from '../../components/ProtectedRoute';

const mockUseAuth = vi.fn();

vi.mock('../../contexts/AuthContext', () => ({
  useAuth: () => mockUseAuth(),
}));

describe('ProtectedRoute', () => {
  it('редиректит на /login если не авторизован', () => {
    mockUseAuth.mockReturnValue({ isAuthenticated: false, loading: false });
    const { container } = render(
      <MemoryRouter>
        <ProtectedRoute><div>Secret</div></ProtectedRoute>
      </MemoryRouter>
    );
    expect(container.textContent).not.toContain('Secret');
  });

  it('показывает загрузку', () => {
    mockUseAuth.mockReturnValue({ isAuthenticated: false, loading: true });
    const { container } = render(
      <MemoryRouter>
        <ProtectedRoute><div>Secret</div></ProtectedRoute>
      </MemoryRouter>
    );
    expect(container.textContent).toContain('Загрузка');
  });

  it('рендерит детей если авторизован', () => {
    mockUseAuth.mockReturnValue({ isAuthenticated: true, loading: false });
    const { container } = render(
      <MemoryRouter>
        <ProtectedRoute><div>Secret Content</div></ProtectedRoute>
      </MemoryRouter>
    );
    expect(container.textContent).toContain('Secret Content');
  });
});
