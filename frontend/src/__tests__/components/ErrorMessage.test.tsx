import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ErrorMessage from '../../components/ErrorMessage';

describe('ErrorMessage', () => {
  it('отображает сообщение об ошибке', () => {
    render(<ErrorMessage message="Ошибка загрузки" />);
    expect(screen.getByText('Ошибка загрузки')).toBeInTheDocument();
  });

  it('кнопка закрытия вызывает onClose', async () => {
    const onClose = vi.fn();
    render(<ErrorMessage message="Ошибка" onClose={onClose} />);
    await userEvent.click(screen.getByText('×'));
    expect(onClose).toHaveBeenCalledOnce();
  });

  it('без onClose кнопка не рендерится', () => {
    render(<ErrorMessage message="Ошибка" />);
    expect(screen.queryByText('×')).not.toBeInTheDocument();
  });
});
