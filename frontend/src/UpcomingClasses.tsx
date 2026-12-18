import { useEffect, useState } from 'react';

type ClassRow = {id:number; batch_name:string; teacher_name:string; classroom_name:string; date:string; start_time:string};
export default function UpcomingClasses({allowed}:{allowed:boolean}) {
  const [rows,setRows]=useState<ClassRow[] | null>(null);
  const [error,setError]=useState(false);
  useEffect(()=>{
    if(!allowed)return;
    const controller=new AbortController();
    fetch('/api/v1/scheduled-classes/?upcoming=1',{signal:controller.signal,credentials:'same-origin',cache:'no-store'})
      .then(r=>{if(!r.ok)throw new Error('Unable to load classes');return r.json();})
      .then(data=>setRows(data.results.slice(0,5)))
      .catch(()=>{if(!controller.signal.aborted)setError(true);});
    return ()=>controller.abort();
  },[allowed]);
  return <div style={{padding:24}}>{!allowed?<p>No permission to view classes.</p>:error?<p role="alert">Unable to load upcoming classes.</p>:rows===null?<p role="status">Loading classes…</p>:!rows.length?<p>No upcoming classes.</p>:rows.map(row=><p key={row.id}><strong>{row.batch_name}</strong> — {row.date} {row.start_time.slice(0,5)} · {row.classroom_name} · {row.teacher_name}</p>)}</div>;
}
