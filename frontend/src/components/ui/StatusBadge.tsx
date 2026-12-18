export default function StatusBadge({status}: {status:'active'|'inactive'}) {
  return <span className={`record-status ${status}`}>{status === 'active' ? 'Active' : 'Inactive'}</span>;
}
