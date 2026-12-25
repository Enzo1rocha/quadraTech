import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Select } from './Select';

describe('Select', () => {
  it('renders options', () => {
    render(
      <Select
        label="Turno"
        options={[
          { value: 'M', label: 'Manhã' },
          { value: 'T', label: 'Tarde' },
        ]}
      />,
    );
    expect(screen.getByRole('option', { name: 'Manhã' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Tarde' })).toBeInTheDocument();
  });

  it('associates label', () => {
    render(
      <Select
        label="Turno"
        options={[{ value: 'M', label: 'Manhã' }]}
      />,
    );
    expect(screen.getByLabelText('Turno')).toBeInTheDocument();
  });
});