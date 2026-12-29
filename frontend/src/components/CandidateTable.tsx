import { Candidate } from '../types/candidate';

interface CandidateTableProps {
  items: Candidate[];
}

function formatDate(value: string | null): string {
  if (!value) return 'Never';
  return value.slice(0, 10);
}

export function CandidateTable({ items }: CandidateTableProps) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Name</th>
            <th>Age</th>
            <th>Education</th>
            <th>Location</th>
            <th>Created</th>
            <th>Last Login</th>
          </tr>
        </thead>
        <tbody>
          {items.map((c) => (
            <tr key={c.id}>
              <td>{c.name}</td>
              <td>{c.age}</td>
              <td>
                <span className="badge">{c.education}</span>
              </td>
              <td>{c.location}</td>
              <td>{formatDate(c.createdAt)}</td>
              <td>{formatDate(c.lastLoginAt)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
