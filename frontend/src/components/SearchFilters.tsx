import { FormEvent } from 'react';
import {
  EDUCATION_OPTIONS,
  GENDER_OPTIONS,
  SearchFiltersState,
  SortField,
  SortOrder,
} from '../types/candidate';

interface SearchFiltersProps {
  filters: SearchFiltersState;
  loading: boolean;
  onChange: (next: SearchFiltersState) => void;
  onSearch: () => void;
  onReset: () => void;
}

export function SearchFilters({
  filters,
  loading,
  onChange,
  onSearch,
  onReset,
}: SearchFiltersProps) {
  function toggleEducation(value: string) {
    const exists = filters.education.includes(value);
    const education = exists
      ? filters.education.filter((item) => item !== value)
      : [...filters.education, value];
    onChange({ ...filters, education, page: 1 });
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    onSearch();
  }

  return (
    <form className="card" onSubmit={handleSubmit}>
      <div className="filters-grid">
        <div>
          <span className="label">Age range</span>
          <div className="range-pair">
            <input
              className="input"
              type="number"
              min={18}
              max={100}
              placeholder="Min"
              aria-label="Minimum age"
              value={filters.minAge}
              onChange={(e) => onChange({ ...filters, minAge: e.target.value, page: 1 })}
            />
            <input
              className="input"
              type="number"
              min={18}
              max={100}
              placeholder="Max"
              aria-label="Maximum age"
              value={filters.maxAge}
              onChange={(e) => onChange({ ...filters, maxAge: e.target.value, page: 1 })}
            />
          </div>
        </div>

        <div>
          <label className="label" htmlFor="filter-gender">
            Gender
          </label>
          <select
            id="filter-gender"
            className="select"
            value={filters.gender}
            onChange={(e) => onChange({ ...filters, gender: e.target.value, page: 1 })}
          >
            <option value="">All</option>
            {GENDER_OPTIONS.map((g) => (
              <option key={g} value={g}>
                {g}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="label" htmlFor="filter-location">
            Location
          </label>
          <input
            id="filter-location"
            className="input"
            type="text"
            placeholder="e.g. Kochi"
            value={filters.location}
            onChange={(e) => onChange({ ...filters, location: e.target.value, page: 1 })}
          />
        </div>

        <div>
          <span className="label">Created date (from / to)</span>
          <div className="range-pair">
            <input
              className="input"
              type="date"
              aria-label="Created from"
              value={filters.createdFrom}
              onChange={(e) => onChange({ ...filters, createdFrom: e.target.value, page: 1 })}
            />
            <input
              className="input"
              type="date"
              aria-label="Created to"
              value={filters.createdTo}
              onChange={(e) => onChange({ ...filters, createdTo: e.target.value, page: 1 })}
            />
          </div>
        </div>

        <div>
          <span className="label">Last login (from / to)</span>
          <div className="range-pair">
            <input
              className="input"
              type="date"
              aria-label="Last login from"
              value={filters.lastLoginFrom}
              onChange={(e) => onChange({ ...filters, lastLoginFrom: e.target.value, page: 1 })}
            />
            <input
              className="input"
              type="date"
              aria-label="Last login to"
              value={filters.lastLoginTo}
              onChange={(e) => onChange({ ...filters, lastLoginTo: e.target.value, page: 1 })}
            />
          </div>
        </div>

        <div>
          <span className="label">Sort by</span>
          <div className="range-pair">
            <select
              className="select"
              aria-label="Sort field"
              value={filters.sortBy}
              onChange={(e) =>
                onChange({ ...filters, sortBy: e.target.value as SortField, page: 1 })
              }
            >
              <option value="createdAt">Created Date</option>
              <option value="lastLoginAt">Last Login</option>
              <option value="age">Age</option>
            </select>
            <select
              className="select"
              aria-label="Sort order"
              value={filters.sortOrder}
              onChange={(e) =>
                onChange({ ...filters, sortOrder: e.target.value as SortOrder, page: 1 })
              }
            >
              <option value="desc">Desc</option>
              <option value="asc">Asc</option>
            </select>
          </div>
        </div>
      </div>

      <div style={{ marginTop: 14 }}>
        <span className="label">Education</span>
        <div className="checkbox-row">
          {EDUCATION_OPTIONS.map((edu) => (
            <label key={edu} className="checkbox-item">
              <input
                type="checkbox"
                checked={filters.education.includes(edu)}
                onChange={() => toggleEducation(edu)}
              />
              {edu}
            </label>
          ))}
        </div>
      </div>

      <div className="filter-actions">
        <div className="button-group">
          <button className="btn btn-primary" type="submit" disabled={loading}>
            {loading ? 'Searching...' : 'Search'}
          </button>
          <button className="btn" type="button" onClick={onReset} disabled={loading}>
            Reset
          </button>
        </div>

        <label className="checkbox-item" style={{ color: 'var(--muted)' }}>
          Per page
          <select
            className="select"
            style={{ width: 'auto' }}
            value={filters.pageSize}
            onChange={(e) =>
              onChange({ ...filters, pageSize: Number(e.target.value), page: 1 })
            }
          >
            <option value={10}>10</option>
            <option value={20}>20</option>
            <option value={50}>50</option>
          </select>
        </label>
      </div>
    </form>
  );
}
