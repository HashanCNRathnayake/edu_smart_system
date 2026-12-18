import Pagination from "./components/ui/Pagination";
import FormSection from './components/ui/FormSection';
import StatusBadge from './components/ui/StatusBadge';
import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { listTeachers, saveTeacher, listTeacherAccounts } from './teacherApi';
import type { Teacher, TeacherInput, TeacherPage } from './teacherApi';
import './StudentManagement.css';

const emptyTeacher: TeacherInput = {first_name:'', last_name:'', joined_on:null, email:'', phone:'', address:'', qualifications:'', employment_type:'full_time', user:null, status:'active'};
const fields = [
  ['first_name','First name','text',100], ['last_name','Last name','text',100],
  ['joined_on','Joined on','date',0], ['email','Email','email',254],
  ['phone','Phone','tel',20], ['qualifications','Qualifications','text',0],
] as const;

interface Props { csrfToken: string; canAdd: boolean; canEdit: boolean; initialAdd: boolean; onChanged: () => void }

export default function TeacherManagement({csrfToken, canAdd, canEdit, initialAdd, onChanged}: Props) {
  const [accounts, setAccounts] = useState<{id:number; username:string}[]>([]);
  const [accountError, setAccountError] = useState('');
  useEffect(() => { const controller = new AbortController(); listTeacherAccounts(controller.signal).then(setAccounts).catch(() => { if (!controller.signal.aborted) setAccountError('Unable to load teacher accounts.'); }); return () => controller.abort(); }, []);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [data, setData] = useState<TeacherPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  const [mode, setMode] = useState<'list'|'add'|'edit'|'view'>(initialAdd && canAdd ? 'add' : 'list');
  const [selected, setSelected] = useState<Teacher | null>(null);
  const [form, setForm] = useState<TeacherInput>({...emptyTeacher});
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState('');
  const [notice, setNotice] = useState('');

  // Cancel outdated searches so a slow response cannot replace newer results.
  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      setLoading(true); setError(''); setData(null);
      listTeachers(search, status, page, controller.signal)
        .then(result => {if (!controller.signal.aborted) setData(result);})
        .catch(err => {if (!controller.signal.aborted) setError(String(err.message));})
        .finally(() => {if (!controller.signal.aborted) setLoading(false);});
    }, 250);
    return () => {window.clearTimeout(timer); controller.abort();};
  }, [search, status, page, revision]);

  function openTeacher(next: 'add'|'edit'|'view', teacher?: Teacher) {
    setSelected(teacher ?? null); setForm(teacher ? {...teacher} : {...emptyTeacher});
    setFormError(''); setNotice(''); setMode(next);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving || (mode === 'add' ? !canAdd : !canEdit)) return;
    setSaving(true); setFormError('');
    try {
      // Only editable fields are sent; identifiers and audit fields are server-owned.
      const input: TeacherInput = {...emptyTeacher};
      for (const key of Object.keys(emptyTeacher) as (keyof TeacherInput)[]) {
        Object.assign(input, {[key]: form[key]});
      }
      await saveTeacher(input, csrfToken, mode === 'edit' ? selected?.id : undefined);
      setNotice(mode === 'add' ? 'Teacher registered successfully.' : 'Teacher updated successfully.');
      setMode('list'); setPage(1); setRevision(v => v + 1); onChanged();
    } catch (err) {setFormError(err instanceof Error ? err.message : 'Unable to save teacher.');}
    finally {setSaving(false);}
  }

  return <section className="student-module">
    <div className="page-heading"><div><h2>Teacher Management</h2><p>Manage institutional teacher records.</p></div>
      {mode === 'list' && canAdd && <button className="student-primary" onClick={() => openTeacher('add')}>Add teacher</button>}
      {mode !== 'list' && <button disabled={saving} onClick={() => setMode('list')}>Back to teachers</button>}
    </div>
    {notice && <p role="status">{notice}</p>}
    {mode === 'list' ? <article className="card student-panel">
      <div className="student-toolbar">
        <label>Search<input value={search} placeholder="Name, ID, email or phone" onChange={e => {setSearch(e.target.value); setPage(1);}}/></label>
        <label>Status<select value={status} onChange={e => {setStatus(e.target.value); setPage(1);}}><option value="">All statuses</option><option value="active">Active</option><option value="inactive">Inactive</option></select></label>
      </div>
      {loading ? <p role="status">Loading teachers…</p> : error ? <p role="alert">{error} <button onClick={() => setRevision(v => v+1)}>Retry</button></p> : data && <>
        <p>{data.count} matching teachers</p>
        {data.results.length === 0 ? <p>No teachers match your search.</p> : <div className="student-table-wrap"><table><thead><tr><th>Teacher ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Status</th><th>Actions</th></tr></thead><tbody>
          {data.results.map(teacher => <tr key={teacher.id}><td>{teacher.teacher_number}</td><td>{teacher.first_name} {teacher.last_name}</td><td>{teacher.email || '—'}</td><td>{teacher.phone || '—'}</td><td><StatusBadge status={teacher.status}/></td><td><button onClick={() => openTeacher('view',teacher)}>View</button>{canEdit && <button onClick={() => openTeacher('edit',teacher)}>Edit</button>}</td></tr>)}
        </tbody></table></div>}
        <Pagination page={page} previous={data.previous} next={data.next} onPage={setPage} />
      </>}
    </article> : <article className="card student-panel">
      <h3>{mode === 'add' ? 'Register teacher' : mode === 'edit' ? 'Edit teacher' : 'Teacher profile'}</h3>
      {selected && <p>Teacher ID: {selected.teacher_number}</p>}
      <form onSubmit={submit}>
        <fieldset disabled={saving || mode === 'view'} className="student-form">
          <FormSection title="Personal information">{fields.slice(0,3).map(([key,label,type,max]) => <label key={key}>{label}{(key === 'first_name' || key === 'last_name') && ' *'}<input type={type} maxLength={max || undefined} required={key === 'first_name' || key === 'last_name'} value={form[key] ?? ''} onChange={e => setForm(p => ({...p,[key]:key === 'joined_on' ? e.target.value || null : e.target.value}))}/></label>)}</FormSection><FormSection title="Contact and additional information">{fields.slice(3).map(([key,label,type,max]) => <label key={key}>{label}{(key === 'first_name' || key === 'last_name') && ' *'}<input type={type} maxLength={max || undefined} required={key === 'first_name' || key === 'last_name'} value={form[key] ?? ''} onChange={e => setForm(p => ({...p,[key]:key === 'joined_on' ? e.target.value || null : e.target.value}))}/></label>)}
          <label>Employment type<select value={form.employment_type} onChange={e => setForm(p => ({...p,employment_type:e.target.value}))}><option value="full_time">Full-time</option><option value="part_time">Part-time</option><option value="contract">Contract</option></select></label>
          <label>Login account<select disabled={!!accountError} value={form.user ?? ''} onChange={e => setForm(p => ({...p,user:e.target.value ? Number(e.target.value) : null}))}><option value="">Not linked</option>{accounts.map(a => <option key={a.id} value={a.id}>{a.username}</option>)}</select>{accountError && <span role="alert">{accountError}</span>}</label>
          <label>Address<textarea value={form.address} onChange={e => setForm(p => ({...p,address:e.target.value}))}/></label>
          <label>Status<select value={form.status} onChange={e => setForm(p => ({...p,status:e.target.value as TeacherInput['status']}))}><option value="active">Active</option><option value="inactive">Inactive</option></select></label>
        </FormSection></fieldset>
        {formError && <p role="alert">{formError}</p>}
        {mode !== 'view' && <button className="student-primary" disabled={saving} type="submit">{saving ? 'Saving…' : 'Save teacher'}</button>}
        {mode === 'view' && canEdit && selected && <button type="button" onClick={() => openTeacher('edit',selected)}>Edit teacher</button>}
      </form>
    </article>}
  </section>;
}
