import { LoginResponse, SearchFiltersState, SearchResponse } from '../types/candidate';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000').replace(/\/$/, '');
const TOKEN_KEY = 'candidate_search_jwt';

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearStoredToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

async function parseErrorMessage(res: Response): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.message === 'string' && data.message.trim()) return data.message;
    if (typeof data?.title === 'string' && data.title.trim()) return data.title;
    if (data?.errors && typeof data.errors === 'object') {
      const first = Object.values(data.errors).flat()[0];
      if (typeof first === 'string') return first;
    }
  } catch {
    // Non-JSON error body
  }
  return `Request failed (${res.status} ${res.statusText || 'Error'})`;
}

export async function login(email: string, password: string): Promise<LoginResponse> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
  } catch {
    throw new ApiError(0, 'Unable to reach the server. Check that the API is running and VITE_API_BASE_URL is correct.');
  }

  if (!res.ok) {
    if (res.status === 401) {
      throw new ApiError(401, 'Invalid email or password.');
    }
    throw new ApiError(res.status, await parseErrorMessage(res));
  }

  return (await res.json()) as LoginResponse;
}

export function buildSearchParams(filters: SearchFiltersState): URLSearchParams {
  const params = new URLSearchParams();

  params.set('page', String(filters.page));
  params.set('pageSize', String(filters.pageSize));

  if (filters.minAge.trim()) params.set('minAge', filters.minAge.trim());
  if (filters.maxAge.trim()) params.set('maxAge', filters.maxAge.trim());
  if (filters.gender) params.set('gender', filters.gender);
  if (filters.location.trim()) params.set('location', filters.location.trim());
  if (filters.education.length > 0) params.set('education', filters.education.join(','));
  if (filters.createdFrom) params.set('createdFrom', filters.createdFrom);
  if (filters.createdTo) params.set('createdTo', filters.createdTo);
  if (filters.lastLoginFrom) params.set('lastLoginFrom', filters.lastLoginFrom);
  if (filters.lastLoginTo) params.set('lastLoginTo', filters.lastLoginTo);

  if (filters.sortBy) params.set('sortBy', filters.sortBy);
  if (filters.sortOrder) params.set('sortOrder', filters.sortOrder);

  return params;
}

export async function searchCandidates(
  filters: SearchFiltersState,
  signal?: AbortSignal,
): Promise<SearchResponse> {
  const token = getStoredToken();
  if (!token) {
    throw new ApiError(401, 'Session expired. Please sign in again.');
  }

  const query = buildSearchParams(filters).toString();
  let res: Response;

  try {
    res = await fetch(`${API_BASE_URL}/api/candidates/search?${query}`, {
      method: 'GET',
      headers: {
        Authorization: `Bearer ${token}`,
      },
      signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw err;
    }
    throw new ApiError(0, 'Network error while fetching candidates. Check that the API is running.');
  }

  if (res.status === 401) {
    clearStoredToken();
    throw new ApiError(401, 'Your session has expired. Please log in again.');
  }

  if (!res.ok) {
    throw new ApiError(res.status, await parseErrorMessage(res));
  }

  return (await res.json()) as SearchResponse;
}
