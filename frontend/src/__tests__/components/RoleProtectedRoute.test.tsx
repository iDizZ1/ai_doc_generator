import { describe, it, expect, vi } from 'vitest';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import RoleProtectedRoute from '../../components/RoleProtectedRoute';

const mockUseAuth = vi.fn();

vi.mock('../../contexts/AuthContext', () => ({
  useAuth: () => mockUseAuth(),
}));

describe('RoleProtectedRoute', () => {
  it('редиректит на /login если не авторизован', () => {
    mockUseAuth.mockReturnValue({ isAuthenticated: false, loading: false, user: null });
    const { container } = render(
      <MemoryRouter>
        <RoleProtectedRoute allowedRoles={['admin']}>
          <div>Admin Panel</div>
        </RoleProtectedRoute>
      </MemoryRouter>
    );
    expect(container.textContent).not.toContain('Admin Panel');
  });

  it('редиректит на /dashboard если роль не подходит', () => {
    mockUseAuth.mockReturnValue({
      isAuthenticated: true,
      loading: false,
      user: { role: 'user' },
    });
    const { container } = render(
      <MemoryRouter>
        <RoleProtectedRoute allowedRoles={['admin']}>
          <div>Admin Panel</div>
        </RoleProtectedRoute>
      </MemoryRouter>
    );
    expect(container.textContent).not.toContain('Admin Panel');
  });

  it('рендерит детей если роль подходит', () => {
    mockUseAuth.mockReturnValue({
      isAuthenticated: true,
      loading: false,
      user: { role: 'admin' },
    });
    const { container } = render(
      <MemoryRouter>
        <RoleProtectedRoute allowedRoles={['admin']}>
          <div>Admin Panel</div>
        </RoleProtectedRoute>
      </MemoryRouter>
    );
    expect(container.textContent).toContain('Admin Panel');
  });

  it('показывает загрузку', () => {
    mockUseAuth.mockReturnValue({ isAuthenticated: false, loading: true, user: null });
    const { container } = render(
      <MemoryRouter>
        <RoleProtectedRoute allowedRoles={['admin']}>
          <div>Admin Panel</div>
        </RoleProtectedRoute>
      </MemoryRouter>
    );
    expect(container.textContent).toContain('Загрузка');
  });
});
