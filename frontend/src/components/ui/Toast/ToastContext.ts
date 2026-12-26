import { createContext, useContext } from 'react';

export type ToastVariant = 'success' | 'error' | 'info' | 'warning';

export interface Toast {
  id: string;
  variant: ToastVariant;
  title?: string;
  description?: string;
  duration: number;
}

export interface ToastContextValue {
  toasts: Toast[];
  push: (
    input: Omit<Toast, 'id' | 'duration'> & { duration?: number },
  ) => string;
  dismiss: (id: string) => void;
  success: (title: string, description?: string) => string;
  error: (title: string, description?: string) => string;
  info: (title: string, description?: string) => string;
  warning: (title: string, description?: string) => string;
}

export const ToastContext = createContext<ToastContextValue | undefined>(
  undefined,
);

export function useToast(): ToastContextValue {
  const ctx = useContext(ToastContext);

  if (!ctx) {
    throw new Error('useToast deve ser usado dentro de <ToastProvider>');
  }

  return ctx;
}