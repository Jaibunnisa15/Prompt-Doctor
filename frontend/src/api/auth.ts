import api, { setToken } from './client';

export interface AuthPayload {
  email: string;
  password: string;
  full_name?: string;
  role?: string;
  username?: string;
}

export async function register(payload: AuthPayload) {
  const response = await api.post('/auth/register', payload);
  const data = response.data.data;
  setToken(data.tokens.access_token, data.tokens.refresh_token);
  return data;
}

export async function login(payload: AuthPayload) {
  const response = await api.post('/auth/login', payload);
  const data = response.data.data;
  setToken(data.tokens.access_token, data.tokens.refresh_token);
  return data;
}

export async function logout() {
  await api.post('/auth/logout');
  localStorage.clear();
}

export async function getProfile() {
  const response = await api.get('/auth/profile');
  return response.data.data;
}
