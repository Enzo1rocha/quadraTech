import { useMutation, useQueryClient } from '@tanstack/react-query';
import { authService } from '../services/auth';
import { CURRENT_USER_KEY } from './useCurrentUser';
import type { LoginPayload } from '../types/auth';

export function useLogin() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: LoginPayload) => authService.login(payload),
    onSuccess: async () => {
      // Força refetch de /me depois do login.
      await queryClient.invalidateQueries({ queryKey: CURRENT_USER_KEY });
    },
  });
}