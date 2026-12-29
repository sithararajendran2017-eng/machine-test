import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError, buildSearchParams, searchCandidates } from '../api/client';
import { useDebounce } from '../hooks/useDebounce';
import {
  DEFAULT_FILTERS,
  SearchFiltersState,
  SearchResponse,
  SortField,
  SortOrder,
} from '../types/candidate';
import { CandidateTable } from './CandidateTable';
import { Pagination } from './Pagination';
import { SearchFilters } from './SearchFilters';

interface CandidateSearchPageProps {
  onUnauthorized: (message: string) => void;
  onLogout: () => void;
}

function readFiltersFromUrl(): SearchFiltersState {
  const params = new URLSearchParams(window.location.search);
  const edu = params.get('education');
  const page = Number(params.get('page') || DEFAULT_FILTERS.page);
  const pageSize = Number(params.get('pageSize') || DEFAULT_FILTERS.pageSize);
  const sortBy = (params.get('sortBy') as SortField) || DEFAULT_FILTERS.sortBy;
  const sortOrder = (params.get('sortOrder') as SortOrder) || DEFAULT_FILTERS.sortOrder;

  return {
    minAge: params.get('minAge') ?? '',
    maxAge: params.get('maxAge') ?? '',
    gender: params.get('gender') ?? '',
    location: params.get('location') ?? '',
    education: edu ? edu.split(',').map((s) => s.trim()).filter(Boolean) : [],
    createdFrom: params.get('createdFrom') ?? '',
    createdTo: params.get('createdTo') ?? '',
    lastLoginFrom: params.get('lastLoginFrom') ?? '',
    lastLoginTo: params.get('lastLoginTo') ?? '',
    sortBy: ['createdAt', 'lastLoginAt', 'age'].includes(sortBy) ? sortBy : 'createdAt',
    sortOrder: sortOrder === 'asc' ? 'asc' : 'desc',
    page: Number.isFinite(page) && page >= 1 ? page : 1,
    pageSize: [10, 20, 50].includes(pageSize) ? pageSize : 20,
  };
}

export function CandidateSearchPage({ onUnauthorized, onLogout }: CandidateSearchPageProps) {
  const [draftFilters, setDraftFilters] = useState<SearchFiltersState>(readFiltersFromUrl);
  const [appliedFilters, setAppliedFilters] = useState<SearchFiltersState>(readFiltersFromUrl);
  const [data, setData] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  // Bonus: debounce location input for search-as-you-type
  const debouncedLocation = useDebounce(draftFilters.location, 350);

  useEffect(() => {
    setAppliedFilters((prev) =>
      prev.location === debouncedLocation ? prev : { ...prev, location: debouncedLocation, page: 1 },
    );
  }, [debouncedLocation]);

  const runSearch = useCallback(
    async (filters: SearchFiltersState) => {
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      // Sync filter state into the URL query string
      const query = buildSearchParams(filters).toString();
      window.history.replaceState(null, '', `${window.location.pathname}?${query}`);

      setLoading(true);
      setError(null);

      try {
        const result = await searchCandidates(filters, controller.signal);
        setData(result);
      } catch (err) {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        if (err instanceof ApiError && err.status === 401) {
          onUnauthorized(err.message);
          return;
        }
        setError(err instanceof ApiError ? err.message : 'Unexpected error loading candidates.');
      } finally {
        if (abortRef.current === controller) {
          setLoading(false);
        }
      }
    },
    [onUnauthorized],
  );

  useEffect(() => {
    runSearch(appliedFilters);
    return () => abortRef.current?.abort();
  }, [appliedFilters, runSearch]);

  function handleSearch() {
    setAppliedFilters({ ...draftFilters, page: 1 });
  }

  function handleReset() {
    setDraftFilters(DEFAULT_FILTERS);
    setAppliedFilters(DEFAULT_FILTERS);
  }

  function handlePageChange(nextPage: number) {
    setDraftFilters((prev) => ({ ...prev, page: nextPage }));
    setAppliedFilters((prev) => ({ ...prev, page: nextPage }));
  }

  return (
    <>
      <header className="topbar">
        <h1>Candidate Search</h1>
        <div className="topbar-meta">
          <button className="btn" type="button" onClick={onLogout}>
            Logout
          </button>
        </div>
      </header>

      <main className="container">
        <SearchFilters
          filters={draftFilters}
          loading={loading}
          onChange={setDraftFilters}
          onSearch={handleSearch}
          onReset={handleReset}
        />

        <section className="card">
          {error && (
            <div className="alert-error" role="alert" style={{ marginBottom: 12 }}>
              {error}
            </div>
          )}

          {loading ? (
            <div className="state-box">Loading candidates...</div>
          ) : !error && data && data.items.length === 0 ? (
            <div className="state-box">No candidates match your filters.</div>
          ) : data && data.items.length > 0 ? (
            <>
              <CandidateTable items={data.items} />
              <Pagination
                page={data.page}
                pageSize={data.pageSize}
                totalCount={data.totalCount}
                loading={loading}
                onPageChange={handlePageChange}
              />
            </>
          ) : null}
        </section>
      </main>
    </>
  );
}
