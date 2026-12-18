export interface TeacherInput {
  first_name: string;
  last_name: string;
  joined_on: string | null;
  email: string;
  phone: string;
  address: string;
  qualifications: string;
  employment_type: string;
  user: number | null;
  status: 'active' | 'inactive';
}
export interface Teacher extends TeacherInput {
  id: number;
  teacher_number: string;
  created_at: string;
  updated_at: string;
}
export interface TeacherPage { count: number; next: string | null; previous: string | null; results: Teacher[] }

// All requests use the existing same-origin session and CSRF protection.
async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api/v1/teachers/${path}`, { ...options, credentials: 'same-origin', cache: 'no-store' });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data && typeof data === 'object'
      ? Object.entries(data).map(([field, value]) => `${field}: ${String(value)}`).join('; ') : '';
    throw new Error(detail || `Request failed (HTTP ${response.status}).`);
  }
  return data as T;
}
export function listTeachers(search: string, status: string, page: number, signal: AbortSignal) {
  return request<TeacherPage>(`?${new URLSearchParams({search, status, page: String(page)})}`, {signal});
}
export function saveTeacher(input: TeacherInput, csrfToken: string, id?: number) {
  return request<Teacher>(id ? `${id}/` : '', {
    method: id ? 'PATCH' : 'POST',
    headers: {'Content-Type': 'application/json', 'X-CSRFToken': csrfToken},
    body: JSON.stringify(input),
  });
}

export function listTeacherAccounts(signal: AbortSignal) { return request<{id:number; username:string}[]>("accounts/", {signal}); }
