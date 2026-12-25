import axios, { AxiosError, type AxiosInstance, type InternalAxiosRequestConfig } from 'axios';
import type { ApiError } from '../types/api';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api';

export const api: AxiosInstance = axios.create({
  baseURL: API_URL,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
});

// ---------- Refresh automático em 401 ----------
let refreshPromise: Promise<void> | null = null;

async function refreshToken(): Promise<void> {
  // Cliente axios puro (sem interceptors) para evitar loop.
  await axios.post(`${API_URL}/auth/refresh/`, {}, { withCredentials: true });
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as InternalAxiosRequestConfig & { _retry?: boolean };

    const isAuthEndpoint =
      original?.url?.includes('/auth/refresh/') ||
      original?.url?.includes('/auth/login/');

    if (error.response?.status === 401 && original && !original._retry && !isAuthEndpoint) {
      original._retry = true;
      try {
        if (!refreshPromise) {
          refreshPromise = refreshToken().finally(() => { refreshPromise = null; });
        }
        await refreshPromise;
        return api(original);
      } catch (refreshErr) {
        return Promise.reject(refreshErr);
      }
    }

    return Promise.reject(error);
  },
);

// ---------- Mapeamento de erro para ApiError ----------
export function toApiError(error: unknown): ApiError {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status ?? 0;
    const data = error.response?.data as Record<string, unknown> | undefined;

    const detail =
      (typeof data?.detail === 'string' && data.detail) ||
      (typeof data?.message === 'string' && data.message) ||
      error.message ||
      'Erro inesperado';

    const code = typeof data?.code === 'string' ? data.code : undefined;
    const canOverride =
      typeof data?.can_override === 'boolean' ? data.can_override : undefined;

    // Erros de validação: { campo: ["msg"] }
    let fieldErrors: Record<string, string[]> | undefined;
    if (status === 400 && data && !data.detail) {
      fieldErrors = {};
      for (const [key, value] of Object.entries(data)) {
        if (Array.isArray(value)) fieldErrors[key] = value.map(String);
        else if (typeof value === 'string') fieldErrors[key] = [value];
      }
    }

    return { status, code, detail, canOverride, fieldErrors };
  }

  return {
    status: 0,
    detail: error instanceof Error ? error.message : 'Erro inesperado',
  };
}