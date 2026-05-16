import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import LoadingSpinner from '../../components/LoadingSpinner';

describe('LoadingSpinner', () => {
  it('рендерит сообщение по умолчанию', () => {
    render(<LoadingSpinner />);
    expect(screen.getByText('Загрузка...')).toBeInTheDocument();
  });

  it('рендерит кастомное сообщение', () => {
    render(<LoadingSpinner message="Подождите..." />);
    expect(screen.getByText('Подождите...')).toBeInTheDocument();
  });
});
