import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ToastProvider } from './Toast';
import { useToast } from './ToastContext'; 



function Trigger() {
  const toast = useToast();
  return (
    <div>
      <button onClick={() => toast.success('Salvo!', 'Registro criado.')}>
        Success
      </button>
      <button onClick={() => toast.error('Erro')}>Error</button>
    </div>
  );
}

describe('Toast', () => {
  it('throws when used outside provider', () => {
    function Bad() {
      useToast();
      return null;
    }
    expect(() => render(<Bad />)).toThrow();
  });

  it('shows success toast after trigger', async () => {
    render(
      <ToastProvider>
        <Trigger />
      </ToastProvider>,
    );
    await userEvent.click(screen.getByText('Success'));
    expect(await screen.findByText('Salvo!')).toBeInTheDocument();
    expect(screen.getByText('Registro criado.')).toBeInTheDocument();
  });

  it('shows error toast after trigger', async () => {
    render(
      <ToastProvider>
        <Trigger />
      </ToastProvider>,
    );
    await userEvent.click(screen.getByText('Error'));
    expect(await screen.findByText('Erro')).toBeInTheDocument();
  });

  it('dismisses when close button is clicked', async () => {
    render(
      <ToastProvider>
        <Trigger />
      </ToastProvider>,
    );
    await userEvent.click(screen.getByText('Success'));
    await screen.findByText('Salvo!');
    await userEvent.click(screen.getByLabelText('Fechar notificação'));
    expect(screen.queryByText('Salvo!')).not.toBeInTheDocument();
  });
});