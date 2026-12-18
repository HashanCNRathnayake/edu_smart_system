export interface StudentInput {
  photo_data?: string;
  first_name: string;
  last_name: string;
  date_of_birth: string | null;
  email: string;
  phone: string;
  address: string;
  guardian_name: string;
  guardian_phone: string;
  status: 'active' | 'inactive';
}
export interface Student extends StudentInput {
  portrait?: string | null;
  id: string;
  student_number: string;
  created_at: string;
  updated_at: string;
}
export interface StudentPage { count: number; next: string | null; previous: string | null; results: Student[] }

// All requests use the existing same-origin session and CSRF protection.
async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api/v1/students/${path}`, { ...options, credentials: 'same-origin', cache: 'no-store' });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data && typeof data === 'object'
      ? Object.entries(data).map(([field, value]) => `${field}: ${String(value)}`).join('; ') : '';
    throw new Error(detail || `Request failed (HTTP ${response.status}).`);
  }
  return data as T;
}
export function listStudents(search: string, status: string, page: number, signal: AbortSignal) {
  return request<StudentPage>(`?${new URLSearchParams({search, status, page: String(page)})}`, {signal});
}
export function saveStudent(input: StudentInput, csrfToken: string, id?: string) {
  return request<Student>(id ? `${id}/` : '', {
    method: id ? 'PATCH' : 'POST',
    headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrfToken},
    body: JSON.stringify(input),
  });
}
