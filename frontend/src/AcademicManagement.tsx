import Pagination from "./components/ui/Pagination";
import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import './StudentManagement.css';

type Kind = 'course' | 'batch' | 'enrolment';
type Rights = Record<Kind, {view:boolean; add:boolean; change:boolean}>;
type RecordData = Record<string, string | number | null>;
type Page = {count:number; next:string|null; previous:string|null; results:RecordData[]};
const paths = {course:'courses', batch:'batches', enrolment:'enrolments'};
const fields: Record<Kind, string[]> = {course:['code','name','description','duration_weeks','fee','status'], batch:['code','course','teacher','start_date','end_date','status'], enrolment:['batch','student','status']};
const links: Record<string,string> = {course:'courses', teacher:'teachers', batch:'batches', student:'students'};
const label = (s:string) => s.replace(/_/g,' ').replace(/^./, c=>c.toUpperCase());
async function request<T>(path:string, options:RequestInit={}):Promise<T> {
  const res = await fetch(`/api/v1/${path}`, {...options, credentials:'same-origin', cache:'no-store'});
  const data = await res.json().catch(()=>null);
  if (!res.ok) throw new Error(data ? JSON.stringify(data) : `HTTP ${res.status}`);
  return data as T;
}
// Follow pagination so relationship selectors never silently omit records.
async function choices(path:string, signal:AbortSignal) {
  const rows:RecordData[]=[];
  for(let page=1;;page++) {
    const data=await request<Page>(`${path}/?page=${page}`, {signal});
    rows.push(...data.results);
    if(!data.next) return rows;
  }
}
export default function AcademicManagement({csrfToken, rights}:{csrfToken:string; rights:Rights}) {
  const [kind,setKind]=useState<Kind>('course');
  const [search,setSearch]=useState(''); const [status,setStatus]=useState('');
  const [page,setPage]=useState(1); const [data,setData]=useState<Page|null>(null);
  const [error,setError]=useState(''); const [loading,setLoading]=useState(true);
  const [revision,setRevision]=useState(0); const [form,setForm]=useState<RecordData|null>(null);
  const [options,setOptions]=useState<Record<string,RecordData[]>>({});
  const [busy,setBusy]=useState(false); const [ready,setReady]=useState(false);
  const allowed=rights[kind];
  useEffect(()=>{
    if(!allowed.view) return;
    const controller=new AbortController(); setLoading(true); setError(''); setData(null);
    const timer=setTimeout(()=>{request<Page>(`${paths[kind]}/?${new URLSearchParams({search,status,page:String(page)})}`,{signal:controller.signal}).then(setData).catch(e=>{if(!controller.signal.aborted)setError(String(e.message));}).finally(()=>{if(!controller.signal.aborted)setLoading(false);});},250);
    return ()=>{clearTimeout(timer);controller.abort();};
  },[kind,search,status,page,revision,allowed.view]);
  const editing=form!==null;
  useEffect(()=>{
    if(!editing)return;
    const controller=new AbortController();setReady(false);setOptions({});
    Promise.all(fields[kind].filter(f=>links[f]).map(async f=>[f,await choices(links[f],controller.signal)] as const)).then(entries=>{if(!controller.signal.aborted){setOptions(Object.fromEntries(entries));setReady(true);}}).catch(e=>{if(!controller.signal.aborted)setError(e.message);});
    return ()=>controller.abort();
  },[editing,kind]);
  function open(row?:RecordData){setError('');setForm(row?{...row}:{status:'active',duration_weeks:1,fee:'0'});}
  async function save(e:FormEvent){
    e.preventDefault();if(!form||busy)return;setBusy(true);setError('');
    const body=Object.fromEntries(fields[kind].filter(f=>form[f]!==undefined).map(f=>[f,form[f]]));
    try {await request(`${paths[kind]}/${form.id?`${form.id}/`:''}`,{method:form.id?'PATCH':'POST',headers:{'Content-Type':'application/json','X-CSRFToken':csrfToken},body:JSON.stringify(body)});setForm(null);setRevision(v=>v+1);}catch(e){setError(e instanceof Error?e.message:'Save failed');}finally{setBusy(false);}
  }
  return <section className="student-module"><h2>Courses and Enrolment</h2><p>Manage academic programmes, batches and student enrolments.</p>
    <div className="student-toolbar">{(Object.keys(paths) as Kind[]).filter(k=>rights[k].view).map(k=><button key={k} disabled={busy} className={kind===k?'student-primary':''} onClick={()=>{setKind(k);setForm(null);setSearch('');setStatus('');setPage(1);setError('');}}>{label(paths[k])}</button>)}</div>
    {error&&<p role="alert">{error}</p>}
    {!allowed.view?<p>Select an available academic module.</p>:form?<form className="card student-panel" onSubmit={save}><h3>{form.id?'Edit':'Register'} {kind}</h3><div className="record-grid">{fields[kind].map(f=><label key={f}>{label(f)}{f!=='description'?' *':''}{f==='status'?<select value={String(form[f]??'active')} onChange={e=>setForm({...form,[f]:e.target.value})}><option value="active">Active</option><option value="inactive">Inactive</option></select>:links[f]?<select required disabled={kind==='enrolment'&&!!form.id} value={String(form[f]??'')} onChange={e=>setForm({...form,[f]:e.target.value})}><option value="">Select {f}</option>{(options[f]??[]).filter(r=>r.status==='active'||String(r.id)===String(form[f])).map(r=><option key={String(r.id)} value={String(r.id)}>{[r.code??r.student_number??r.teacher_number,r.name??r.first_name,r.last_name].filter(Boolean).join(' ')}</option>)}</select>:f==='description'?<textarea value={String(form[f]??'')} onChange={e=>setForm({...form,[f]:e.target.value})}/>:<input required type={f.endsWith('_date')?'date':f==='fee'||f==='duration_weeks'?'number':'text'} min={f==='fee'?0:f==='duration_weeks'?1:undefined} step={f==='fee'?'0.01':undefined} value={String(form[f]??'')} onChange={e=>setForm({...form,[f]:e.target.value})}/>}</label>)}</div><div className="student-toolbar"><button type="button" disabled={busy} onClick={()=>{setForm(null);setError('');}}>Cancel</button><button className="student-primary" disabled={busy||!ready}>{busy?'Saving…':'Save'}</button></div></form>:<div className="card student-panel"><div className="student-toolbar"><label>Search<input value={search} onChange={e=>{setSearch(e.target.value);setPage(1);}}/></label><label>Status<select value={status} onChange={e=>{setStatus(e.target.value);setPage(1);}}><option value="">All statuses</option><option value="active">Active</option><option value="inactive">Inactive</option></select></label>{allowed.add&&<button className="student-primary" onClick={()=>open()}>Add {kind}</button>}</div>{loading?<p role="status">Loading…</p>:data?<><p>{data.count} matching records</p><div className="student-table-wrap"><table><thead><tr>{fields[kind].map(f=><th key={f}>{label(f)}</th>)}<th>Actions</th></tr></thead><tbody>{data.results.map(r=><tr key={String(r.id)}>{fields[kind].map(f=><td key={f}>{String(r[`${f}_name`]??r[f]??'—')}</td>)}<td>{allowed.change&&<button onClick={()=>open(r)}>Edit</button>}</td></tr>)}</tbody></table></div>{!data.count&&<p>No matching records.</p>}<Pagination page={page} previous={data.previous} next={data.next} onPage={setPage} /></>:null}</div>}
  </section>;
}
