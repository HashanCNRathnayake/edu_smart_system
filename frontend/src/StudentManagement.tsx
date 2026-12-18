import StudentOverview from "./StudentOverview";
import { StudentLookup } from "./AttendanceManagement";
import { QRCodeSVG } from "qrcode.react";
import Pagination from "./components/ui/Pagination";
import FormSection from './components/ui/FormSection';
import StatusBadge from './components/ui/StatusBadge';
import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { listStudents, saveStudent } from './studentApi';
import type { Student, StudentInput, StudentPage } from './studentApi';
import './StudentManagement.css';

const emptyStudent: StudentInput = {first_name:'', last_name:'', date_of_birth:null, email:'', phone:'', address:'', guardian_name:'', guardian_phone:'', status:'active'};
const fields = [
  ['first_name','First name','text',100], ['last_name','Last name','text',100],
  ['date_of_birth','Date of birth','date',0], ['email','Email','email',254],
  ['phone','Phone','tel',20], ['guardian_name','Guardian name','text',200],
  ['guardian_phone','Guardian phone','tel',20],
] as const;

interface Props { csrfToken: string; canAdd: boolean; canEdit: boolean; initialAdd: boolean; onChanged: () => void }

export default function StudentManagement({csrfToken, canAdd, canEdit, initialAdd, onChanged}: Props) {
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [data, setData] = useState<StudentPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  const [mode, setMode] = useState<'list'|'add'|'edit'|'view'>(initialAdd && canAdd ? 'add' : 'list');
  const [selected, setSelected] = useState<Student | null>(null);
  const [form, setForm] = useState<StudentInput>({...emptyStudent});
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState('');
  const [notice, setNotice] = useState('');

  // Cancel outdated searches so a slow response cannot replace newer results.
  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      setLoading(true); setError(''); setData(null);
      listStudents(search, status, page, controller.signal)
        .then(result => {if (!controller.signal.aborted) setData(result);})
        .catch(err => {if (!controller.signal.aborted) setError(String(err.message));})
        .finally(() => {if (!controller.signal.aborted) setLoading(false);});
    }, 250);
    return () => {window.clearTimeout(timer); controller.abort();};
  }, [search, status, page, revision]);

  function openStudent(next: 'add'|'edit'|'view', student?: Student) {
    setSelected(student ?? null); setForm(student ? {...student} : {...emptyStudent});
    setFormError(''); setNotice(''); setMode(next);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving || (mode === 'add' ? !canAdd : !canEdit)) return;
    setSaving(true); setFormError('');
    try {
      // Only editable fields are sent; identifiers and audit fields are server-owned.
      const input: StudentInput = {...emptyStudent};
      for (const key of Object.keys(emptyStudent) as (keyof StudentInput)[]) {
        Object.assign(input, {[key]: form[key]});
      }
      if (form.photo_data) input.photo_data = form.photo_data;
      await saveStudent(input, csrfToken, mode === 'edit' ? selected?.id : undefined);
      setNotice(mode === 'add' ? 'Student registered successfully.' : 'Student updated successfully.');
      setMode('list'); setPage(1); setRevision(v => v + 1); onChanged();
    } catch (err) {setFormError(err instanceof Error ? err.message : 'Unable to save student.');}
    finally {setSaving(false);}
  }

  return <section className="student-module">
    <div className="page-heading"><div><h2>Student Management</h2><p>Manage institutional student records.</p></div>
      {mode === 'list' && canAdd && <button className="student-primary" onClick={() => openStudent('add')}>Add student</button>}
      {mode !== 'list' && <button disabled={saving} onClick={() => setMode('list')}>Back to students</button>}
    </div>
    {mode === 'list' && <StudentLookup/>}
    {notice && <p role="status">{notice}</p>}
    {mode === 'list' ? <article className="card student-panel">
      <div className="student-toolbar">
        <label>Search<input value={search} placeholder="Name, ID, email or phone" onChange={e => {setSearch(e.target.value); setPage(1);}}/></label>
        <label>Status<select value={status} onChange={e => {setStatus(e.target.value); setPage(1);}}><option value="">All statuses</option><option value="active">Active</option><option value="inactive">Inactive</option></select></label>
      </div>
      {loading ? <p role="status">Loading students…</p> : error ? <p role="alert">{error} <button onClick={() => setRevision(v => v+1)}>Retry</button></p> : data && <>
        <p>{data.count} matching students</p>
        {data.results.length === 0 ? <p>No students match your search.</p> : <div className="student-table-wrap"><table><thead><tr><th>Student ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Status</th><th>Actions</th></tr></thead><tbody>
          {data.results.map(student => <tr key={student.id}><td>{student.student_number}</td><td>{student.first_name} {student.last_name}</td><td>{student.email || '—'}</td><td>{student.phone || '—'}</td><td><StatusBadge status={student.status}/></td><td><button onClick={() => openStudent('view',student)}>View</button>{canEdit && <button onClick={() => openStudent('edit',student)}>Edit</button>}</td></tr>)}
        </tbody></table></div>}
        <Pagination page={page} previous={data.previous} next={data.next} onPage={setPage} />
      </>}
    </article> : <article className="card student-panel">
      <h3>{mode === 'add' ? 'Register student' : mode === 'edit' ? 'Edit student' : 'Student profile'}</h3>
      {selected && <p>Student ID: {selected.student_number}</p>}{mode === 'view' && selected && <div><QRCodeSVG value={selected.student_number} size={150}/><p>Student identification QR</p></div>}
      {mode === "view" && selected && <StudentOverview key={selected.id} student={selected}/>}
      <form onSubmit={submit}>
        <fieldset disabled={saving || mode === 'view'} className="student-form">
          <FormSection title="Student photograph">{(form.photo_data || selected?.portrait) && <img alt="Student portrait" src={form.photo_data || selected?.portrait || ''} width={120}/>}<label>Upload or capture photograph<input type="file" accept="image/jpeg,image/png,image/webp" onChange={e=>{const file=e.target.files?.[0];if(!file)return;if(file.size>5*1024*1024){setFormError('Maximum photo size is 5 MB.');return;}const reader=new FileReader();reader.onload=()=>setForm(p=>({...p,photo_data:String(reader.result)}));reader.readAsDataURL(file);}}/></label></FormSection><FormSection title="Personal information">{fields.slice(0,3).map(([key,label,type,max]) => <label key={key}>{label}{(key === 'first_name' || key === 'last_name') && ' *'}<input type={type} maxLength={max || undefined} required={key === 'first_name' || key === 'last_name'} value={form[key] ?? ''} onChange={e => setForm(p => ({...p,[key]:key === 'date_of_birth' ? e.target.value || null : e.target.value}))}/></label>)}</FormSection><FormSection title="Contact and additional information">{fields.slice(3).map(([key,label,type,max]) => <label key={key}>{label}{(key === 'first_name' || key === 'last_name') && ' *'}<input type={type} maxLength={max || undefined} required={key === 'first_name' || key === 'last_name'} value={form[key] ?? ''} onChange={e => setForm(p => ({...p,[key]:key === 'date_of_birth' ? e.target.value || null : e.target.value}))}/></label>)}
          <label>Address<textarea value={form.address} onChange={e => setForm(p => ({...p,address:e.target.value}))}/></label>
          <label>Status<select value={form.status} onChange={e => setForm(p => ({...p,status:e.target.value as StudentInput['status']}))}><option value="active">Active</option><option value="inactive">Inactive</option></select></label>
        </FormSection></fieldset>
        {formError && <p role="alert">{formError}</p>}
        {mode !== 'view' && <button className="student-primary" disabled={saving} type="submit">{saving ? 'Saving…' : 'Save student'}</button>}
        {mode === 'view' && canEdit && selected && <button type="button" onClick={() => openStudent('edit',selected)}>Edit student</button>}
      </form>
    </article>}
  </section>;
}
