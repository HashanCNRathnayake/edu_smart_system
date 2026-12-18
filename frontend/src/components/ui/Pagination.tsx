/** Shared pagination keeps labels and buttons aligned in every directory. */
export default function Pagination({page, previous, next, onPage}: {
  page: number; previous: string | null; next: string | null; onPage: (page: number) => void;
}) {
  return <nav className="student-pagination" aria-label="Pagination">
    <button type="button" disabled={!previous} onClick={() => onPage(page - 1)}>Previous</button>
    <span aria-live="polite">Page {page}</span>
    <button type="button" disabled={!next} onClick={() => onPage(page + 1)}>Next</button>
  </nav>;
}
