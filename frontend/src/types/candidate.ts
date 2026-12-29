export interface Candidate {
  id: number;
  name: string;
  age: number;
  gender?: string;
  education: string;
  location: string;
  createdAt: string;
  lastLoginAt: string | null;
}

export interface SearchResponse {
  page: number;
  pageSize: number;
  totalCount: number;
  items: Candidate[];
}

export interface LoginResponse {
  token: string;
  expiresIn: number;
}

export type SortField = 'createdAt' | 'lastLoginAt' | 'age';
export type SortOrder = 'asc' | 'desc';

export interface SearchFiltersState {
  minAge: string;
  maxAge: string;
  gender: string;
  location: string;
  education: string[];
  createdFrom: string;
  createdTo: string;
  lastLoginFrom: string;
  lastLoginTo: string;
  sortBy: SortField;
  sortOrder: SortOrder;
  page: number;
  pageSize: number;
}

export const EDUCATION_OPTIONS = ['B.Tech', 'M.Tech', 'MBA', 'MCA', 'PhD'] as const;
export const GENDER_OPTIONS = ['Female', 'Male', 'Other'] as const;

export const DEFAULT_FILTERS: SearchFiltersState = {
  minAge: '',
  maxAge: '',
  gender: '',
  location: '',
  education: [],
  createdFrom: '',
  createdTo: '',
  lastLoginFrom: '',
  lastLoginTo: '',
  sortBy: 'createdAt',
  sortOrder: 'desc',
  page: 1,
  pageSize: 20,
};
