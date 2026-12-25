import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Modal } from './Modal';

describe('Modal', () => {
  it('renders nothing when closed', () => {
    render(
      <Modal open={false} onClose={() => {}}>
        conteúdo
      </Modal>,
    );
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('renders content when open', () => {
    render(
      <Modal open onClose={() => {}} title="Título">
        conteúdo
      </Modal>,
    );
    expect(screen.getByRole('dialog')).toBeInTheDocument();
    expect(screen.getByText('Título')).toBeInTheDocument();
    expect(screen.getByText('conteúdo')).toBeInTheDocument();
  });

  it('closes on escape', async () => {
    const onClose = vi.fn();
    render(
      <Modal open onClose={onClose}>
        conteúdo
      </Modal>,
    );
    await userEvent.keyboard('{Escape}');
    expect(onClose).toHaveBeenCalledOnce();
  });

  it('closes on overlay click', async () => {
    const onClose = vi.fn();
    render(
      <Modal open onClose={onClose}>
        conteúdo
      </Modal>,
    );
    // O overlay é o primeiro filho do dialog
    const dialog = screen.getByRole('dialog');
    const overlay = dialog.firstElementChild as HTMLElement;
    await userEvent.click(overlay);
    expect(onClose).toHaveBeenCalledOnce();
  });

  it('does not close on escape when closeOnEscape is false', async () => {
  const onClose = vi.fn();
  render(
    <Modal open onClose={onClose} closeOnEscape={false}>
      conteúdo
    </Modal>,
  );
  await userEvent.keyboard('{Escape}');
  expect(onClose).not.toHaveBeenCalled();
});

it('does not close on overlay click when closeOnOverlayClick is false', async () => {
  const onClose = vi.fn();
  render(
    <Modal open onClose={onClose} closeOnOverlayClick={false}>
      conteúdo
    </Modal>,
  );
  const dialog = screen.getByRole('dialog');
  const overlay = dialog.firstElementChild as HTMLElement;
  await userEvent.click(overlay);
  expect(onClose).not.toHaveBeenCalled();
});

  it('closes on close button click', async () => {
    const onClose = vi.fn();
    render(
      <Modal open onClose={onClose} title="Título">
        conteúdo
      </Modal>,
    );
    await userEvent.click(screen.getByLabelText('Fechar'));
    expect(onClose).toHaveBeenCalledOnce();
  });
});