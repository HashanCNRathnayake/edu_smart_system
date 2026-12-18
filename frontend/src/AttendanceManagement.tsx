import { useEffect, useRef, useState } from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { BrowserQRCodeReader } from '@zxing/browser';
import './StudentManagement.css';

type Rights = {view:boolean; add:boolean; change:boolean};
type ClassRow = {id:number; label:string; status:string};
type StudentRow = {student_number:string; name:string; status:string|null};
const statuses = ['present','absent','late','excused'];
async function request<T>(path:string, options:RequestInit={}):Promise<T> {
  const response = await fetch(`/api/v1/attendance/${path}`, {...options, credentials:'same-origin', cache:'no-store'});
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : JSON.stringify(data));
  return data as T;
}
type Identity = {student_number:string; name:string; portrait:string|null; student_status:string};
type Lookup = Identity & {enrolments:{batch__code:string;status:string}[]; attendance:{status:string;total:number}[]};
function IdentityCard({student}:{student:Identity}) {
  return <div className="card student-panel">{student.portrait&&<img src={student.portrait} alt="Student portrait" width={100}/>}<h3>{student.name}</h3><p>{student.student_number} · {student.student_status}</p></div>;
}
// Decode locally; the uploaded QR image is not sent to the server.
async function decodeImage(file:File) {
  if(file.size>10*1024*1024) throw new Error('QR image must be under 10 MB.');
  const url=URL.createObjectURL(file);
  try{return (await new BrowserQRCodeReader().decodeFromImageUrl(url)).getText();}
  finally{URL.revokeObjectURL(url);}
}
export function StudentLookup() {
  const [number,setNumber]=useState(''); const [student,setStudent]=useState<Lookup|null>(null); const [error,setError]=useState('');
  async function lookup(value:string){setError('');setStudent(null);try{setStudent(await request<Lookup>(`lookup/?${new URLSearchParams({number:value})}`));}catch(e){setError(String(e));}}
  return <div className="card student-panel"><h3>Student lookup (does not mark attendance)</h3><form onSubmit={e=>{e.preventDefault();void lookup(number);}}><label>Student number<input required value={number} onChange={e=>setNumber(e.target.value)}/></label><button>Find student</button></form><label>Upload QR image<input type="file" accept="image/*" onChange={e=>{const f=e.target.files?.[0];if(f)void decodeImage(f).then(lookup).catch(e=>setError(String(e)));}}/></label>{error&&<p role="alert">{error}</p>}{student&&<><IdentityCard student={student}/><QRCodeSVG value={student.student_number} size={150}/><h4>Enrolments</h4>{student.enrolments.map((r,i)=><p key={i}>{r.batch__code} · {r.status}</p>)}<h4>Attendance history totals</h4>{student.attendance.map(r=><p key={r.status}>{r.status}: {r.total}</p>)}<p>Open Payments to view financial information if authorized.</p></>}</div>;
}
export default function AttendanceManagement({csrfToken,rights}:{csrfToken:string;rights:Rights}) {
  const [identified,setIdentified]=useState<{student:Identity;batch:string;status:string}|null>(null);
  const [classes,setClasses]=useState<ClassRow[]>([]);
  const [selected,setSelected]=useState('');
  const [rows,setRows]=useState<StudentRow[]|null>(null);
  const [code,setCode]=useState(''); const [error,setError]=useState(''); const [message,setMessage]=useState('');
  const [busy,setBusy]=useState(false); const [camera,setCamera]=useState(false); const [revision,setRevision]=useState(0);
  const [identity,setIdentity]=useState(''); const [search,setSearch]=useState('');
  const video=useRef<HTMLVideoElement>(null); const lock=useRef(false);
  useEffect(()=>{const c=new AbortController(); request<ClassRow[]>('classes/',{signal:c.signal}).then(setClasses).catch(e=>{if(!c.signal.aborted)setError(e.message);});return ()=>c.abort();},[]);
  useEffect(()=>{if(!selected)return;const c=new AbortController();request<StudentRow[]>(`classes/${selected}/`,{signal:c.signal}).then(setRows).catch(e=>{if(!c.signal.aborted)setError(e.message);});return ()=>c.abort();},[selected,revision]);
  async function mark(number:string,status:string,scan=false) {
    if(lock.current||!selected)return;
    lock.current=true;setBusy(true);setError('');setMessage('');setIdentified(null);
    try {const result=await request<{detail:string;student:Identity;batch:string;status:string}>(`classes/${selected}/`,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':csrfToken},body:JSON.stringify({student_number:number,status,scan})});setMessage(result.detail);setIdentified(result);setCode('');setRevision(v=>v+1);}
    catch(e){setError(e instanceof Error?e.message:'Unable to save attendance.');}
    finally{lock.current=false;setBusy(false);}
  }
  // Stop the camera after one successful decode or when leaving this page.
  useEffect(()=>{
    if(!camera||!video.current)return;
    let disposed=false;let decoded=false;let controls:{stop:()=>void}|undefined;
    const reader=new BrowserQRCodeReader();
    reader.decodeFromVideoDevice(undefined,video.current,(result,_error,control)=>{
      if(result&&!disposed&&!decoded){decoded=true;control.stop();setCamera(false);void mark(result.getText(),'present',true);}
    }).then(c=>{controls=c;if(disposed)c.stop();}).catch(e=>{if(!disposed){setError(String(e));setCamera(false);}});
    return ()=>{disposed=true;controls?.stop();};
    // The selected class cannot change while the camera is open.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  },[camera]);
  const writable=classes.find(c=>String(c.id)===selected)?.status==='scheduled';
  return <section className="student-module"><h2>Attendance Management</h2><p>Mark attendance and review class records.</p><div className="card student-panel">
    <label>Scheduled class<select disabled={busy||camera} value={selected} onChange={e=>{setSelected(e.target.value);setIdentified(null);setRows(null);setIdentity('');setError('');setMessage('');}}><option value="">Select scheduled class</option>{classes.map(c=><option key={c.id} value={c.id}>{c.label} ({c.status})</option>)}</select></label>
    {error&&<p role="alert">{error}</p>}{message&&<p role="status">{message}</p>}{identified&&<><IdentityCard student={identified.student}/><p>Batch: {identified.batch} · Attendance: {identified.status}</p></>}
    {selected&&writable&&rights.add&&<><form className="student-toolbar" onSubmit={e=>{e.preventDefault();void mark(code,'present',true);}}><label>Student number<input required value={code} onChange={e=>setCode(e.target.value)} disabled={busy||camera}/></label><button className="student-primary" disabled={busy||camera}>Mark present</button><button type="button" disabled={busy} onClick={()=>setCamera(v=>!v)}>{camera?'Stop camera':'Scan QR code'}</button></form><label>Upload QR image<input type="file" accept="image/*" disabled={busy||camera} onChange={e=>{const f=e.target.files?.[0];if(f){setBusy(true);void decodeImage(f).then(v=>mark(v,'present',true)).catch(e=>setError(String(e))).finally(()=>setBusy(false));}}}/></label>{camera&&<video ref={video} muted autoPlay playsInline style={{maxWidth:'100%',width:420}}/>}</>}
    {!selected?<p>Select a class to view its roster.</p>:rows===null?<p role="status">Loading roster…</p>:<><p>{statuses.map(s=>`${s}: ${rows.filter(r=>r.status===s).length}`).join(' · ')} · Unmarked: {rows.filter(r=>!r.status).length}</p><label>Search roster<input value={search} onChange={e=>setSearch(e.target.value)}/></label><div className="student-table-wrap"><table><thead><tr><th>Student ID</th><th>Name</th><th>Attendance</th><th>Identification</th></tr></thead><tbody>{rows.filter(r=>`${r.name} ${r.student_number}`.toLowerCase().includes(search.toLowerCase())).map(r=><tr key={r.student_number}><td>{r.student_number}</td><td>{r.name}</td><td><select aria-label={`Attendance for ${r.name}`} value={r.status??''} disabled={busy||camera||!writable||!(r.status?rights.change:rights.add)} onChange={e=>void mark(r.student_number,e.target.value)}><option value="" disabled>Unmarked</option>{statuses.map(s=><option key={s} value={s}>{s}</option>)}</select></td><td><button onClick={()=>setIdentity(v=>v===r.student_number?'':r.student_number)}>Show QR code</button></td></tr>)}</tbody></table></div>{!rows.length&&<p>No eligible students or historical records.</p>}{identity&&<div><h3>{identity}</h3><QRCodeSVG value={identity} size={150}/><button onClick={()=>setIdentity('')}>Close QR code</button></div>}</>}
  </div></section>;
}
export function AttendanceSummary({allowed}:{allowed:boolean}) {
  const [data,setData]=useState<{present:number;late:number;absent:number;excused:number}|null>(null);const [error,setError]=useState(false);
  useEffect(()=>{if(!allowed)return;const c=new AbortController();request<{present:number;late:number;absent:number;excused:number}>('summary/',{signal:c.signal}).then(setData).catch(()=>{if(!c.signal.aborted)setError(true);});return ()=>c.abort();},[allowed]);
  return <><strong>{data?data.present+data.late:'—'}</strong><small>{!allowed?'No permission':error?'Unable to load attendance':data?`${data.present} present · ${data.late} late (class records)`:'Loading attendance…'}</small></>;
}
