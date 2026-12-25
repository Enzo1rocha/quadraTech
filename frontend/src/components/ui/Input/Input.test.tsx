import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Input } from './Input';

describe('Input', () => {
  it('associates label and input via htmlFor', () => {
    render(<Input label="E-mail" />);
    const input = screen.getByLabelText('E-mail');
    expect(input).toBeInTheDocument();
  });

  it('sets aria-invalid when error exists', () => {
    render(<Input label="E-mail" error="Obrigatório" />);
    expect(screen.getByLabelText('E-mail')).toHaveAttribute('aria-invalid', 'true');
  });

  it('renders error message', () => {
    render(<Input label="E-mail" error="Obrigatório" />);
    expect(screen.getByText('Obrigatório')).toBeInTheDocument();
  });

  it('renders helper text when no error', () => {
    render(<Input label="E-mail" helperText="Ajuda" />);
    expect(screen.getByText('Ajuda')).toBeInTheDocument();
  });

  it('hides helper text when error exists', () => {
    render(<Input label="E-mail" helperText="Ajuda" error="Erro" />);
    expect(screen.queryByText('Ajuda')).not.toBeInTheDocument();
    expect(screen.getByText('Erro')).toBeInTheDocument();
  });
});