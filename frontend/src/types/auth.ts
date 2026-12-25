export type Role = 'ADMIN' | 'DIRECTOR' | 'TEACHER' | 'SUPPORT';

export interface User {
  id: string;
  name: string;
  email: string;
  role: Role;
  position: string;
  telephone: string;
  profile_image_url: string | null;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface MessageResponse {
  message: string;
}