import type { Role, User } from '../types/auth';

export type Permission =
  | 'users:manage'
  | 'users:manage-admin'
  | 'roles:change'
  | 'venues:manage'
  | 'venues:status'
  | 'classes:manage'
  | 'reservations:create'
  | 'reservations:cancel-any'
  | 'reservations:override-holiday'
  | 'materials:manage'
  | 'materials:adjust'
  | 'notices:manage'
  | 'notices:manage-maintenance'
  | 'help:manage'
  | 'logs:view'
  | 'reports:export';

// Espelha a matriz de permissões do SRS (seção 4).
const PERMISSIONS: Record<Permission, Role[]> = {
  'users:manage': ['ADMIN', 'DIRECTOR'],
  'users:manage-admin': ['ADMIN'],
  'roles:change': ['ADMIN'],
  'venues:manage': ['ADMIN', 'DIRECTOR'],
  'venues:status': ['ADMIN', 'DIRECTOR', 'SUPPORT'],
  'classes:manage': ['ADMIN', 'DIRECTOR'],
  'reservations:create': ['ADMIN', 'DIRECTOR', 'TEACHER', 'SUPPORT'],
  'reservations:cancel-any': ['ADMIN', 'DIRECTOR', 'SUPPORT'],
  'reservations:override-holiday': ['ADMIN', 'DIRECTOR', 'SUPPORT'],
  'materials:manage': ['ADMIN', 'DIRECTOR', 'SUPPORT'],
  'materials:adjust': ['ADMIN', 'DIRECTOR', 'SUPPORT'],
  'notices:manage': ['ADMIN', 'DIRECTOR'],
  'notices:manage-maintenance': ['ADMIN', 'DIRECTOR', 'SUPPORT'],
  'help:manage': ['ADMIN', 'DIRECTOR', 'SUPPORT'],
  'logs:view': ['ADMIN', 'DIRECTOR', 'SUPPORT'],
  'reports:export': ['ADMIN', 'DIRECTOR', 'TEACHER', 'SUPPORT'],
};

export function hasPermission(
  user: User | null | undefined,
  permission: Permission,
): boolean {
  if (!user) return false;
  return PERMISSIONS[permission].includes(user.role);
}

export function usePermissions(user: User | null | undefined) {
  return {
    can: (permission: Permission) => hasPermission(user, permission),
    role: user?.role,
    isAdmin: user?.role === 'ADMIN',
    isDirector: user?.role === 'DIRECTOR',
    isTeacher: user?.role === 'TEACHER',
    isSupport: user?.role === 'SUPPORT',
  };
}