import { api } from '../lib/api';
import type { User, LoginPayload, MessageResponse } from '../types/auth';

export const authService = {
  async login(payload: LoginPayload): Promise<MessageResponse> {
    const { data } = await api.post<MessageResponse>('/auth/login/', payload);
    return data;
  },

  async logout(): Promise<MessageResponse> {
    const { data } = await api.post<MessageResponse>('/auth/logout/');
    return data;
  },

  async me(): Promise<User> {
    const { data } = await api.get<User>('/auth/me/');
    return data;
  },

  async refresh(): Promise<MessageResponse> {
    const { data } = await api.post<MessageResponse>('/auth/refresh/');
    return data;
  },
};