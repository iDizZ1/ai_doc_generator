import { describe, it, expect, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AuthProvider } from '../../contexts/AuthContext';

vi.mock('../../services/authService', () => ({
  authService: {
    isAuthenticated: vi.fn(() => false),
    silentRefresh: vi.fn(() => Promise.resolve(false)),
    getCurrentUser: vi.fn(),
    logout: vi.fn(),
    login: vi.fn(),
  },
}));

describe('AuthProvider', () => {
  it('рендерит детей', async () => {
    render(
      <MemoryRouter>
        <AuthProvider>
          <div>Child Content</div>
        </AuthProvider>
      </MemoryRouter>
    );
    await waitFor(() => {
      expect(screen.getByText('Child Content')).toBeInTheDocument();
    });
  });
});
