import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:5000/api/v1',
  headers: {
    'Content-Type': 'application/json'
  }
});

api.interceptors.request.use((config) => {
  const token = window.localStorage.getItem('access_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function setToken(accessToken: string, refreshToken?: string) {
  window.localStorage.setItem('access_token', accessToken);
  if (refreshToken) {
    window.localStorage.setItem('refresh_token', refreshToken);
  }
}

export function clearToken() {
  window.localStorage.removeItem('access_token');
  window.localStorage.removeItem('refresh_token');
}

export default api;
