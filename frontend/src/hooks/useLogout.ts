import { useMutation, useQueryClient } from '@tanstack/react-query';
import { authService } from '../services/auth';

export function useLogout() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => authService.logout(),
    onSuccess: () => {
      queryClient.clear();
    },
  });
}