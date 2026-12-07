'use client';
import { useEffect, useRef, useState } from 'react';
import { ArrowDownWideNarrow, CheckCircle2, Mail, X } from 'lucide-react';

type RecordRow = {id:number; contact_id:number|null; company_name:string; founder_name:string; email_address:string; deliverability_score:number; identity_accuracy_score:number; email_draft:{id:number;subject:string;body:string}|null};
type BatchProgress = {total:number; processed:number; succeeded:number; failed:number; skipped:number; current:string; failures:string[]; stopped:boolean};

function Score({value}:{value:number}) {
  return <div className="verification-score"><span>{value.toFixed(2)}%</span><div className="score-track" role="progressbar" aria-label="Verification score" aria-valuenow={value} aria-valuemin={0} aria-valuemax={100}><div style={{width:`${value}%`}} /></div></div>;
}

function DraftDialog({record,onClose}:{record:RecordRow;onClose:()=>void}) {
  const ref=useRef<HTMLDialogElement>(null);
  const [sending,setSending]=useState(false);
  const [feedback,setFeedback]=useState('');
  const [sent,setSent]=useState(false);
  useEffect(()=>{ref.current?.showModal();},[]);
  const testInMailpit=async()=>{
    if(!record.email_draft || sending) return;
    setSending(true);setFeedback('');setSent(false);
    try {
      const response=await fetch(`/api/drafts/${record.email_draft.id}/test-send`,{method:'POST'});
      const data=await response.json();
      if(!response.ok) throw new Error(data.detail||'Could not send the test to Mailpit.');
      setSent(true);setFeedback('Captured in Mailpit. No email was sent to the founder.');
    } catch(error) {setFeedback(error instanceof Error?error.message:'Could not send the test to Mailpit.');}
    finally {setSending(false);}
  };
  return <dialog ref={ref} className="draft-dialog" onClose={onClose} aria-labelledby="draft-dialog-title">
    <div className="draft-dialog-header"><div className="draft-dialog-icon"><Mail size={18}/></div><div className="draft-dialog-title"><span>EMAIL DRAFT</span><h2 id="draft-dialog-title">Message to {record.founder_name||'founder'}</h2><p>{record.company_name} · {record.email_address||'Email unavailable'}</p></div><button type="button" className="draft-dialog-close" onClick={()=>ref.current?.close()} aria-label="Close draft"><X size={19}/></button></div>
    <div className="draft-dialog-content"><div className="draft-subject"><span>SUBJECT</span><strong>{record.email_draft?.subject||'No subject'}</strong></div><div className="draft-body"><span>MESSAGE</span><p>{record.email_draft?.body||'No message'}</p></div></div>
    <div className="draft-dialog-footer"><div><span>This is a saved draft. Open the contact in Discover to edit it.</span>{feedback&&<p className={sent?'draft-test-success':'draft-test-error'} role="status">{feedback} {sent&&<a href="http://localhost:8025" target="_blank" rel="noreferrer">Open Mailpit</a>}</p>}</div><div className="draft-dialog-actions"><button type="button" className="secondary" onClick={()=>ref.current?.close()}>Close</button><button type="button" className="primary" disabled={sending} onClick={testInMailpit}>{sending?'Sending…':'Test in Mailpit'}</button></div></div>
  </dialog>;
}

export default function Verification() {
  const [records,setRecords] = useState<RecordRow[]>([]);
  const [error,setError] = useState('');
  const [loading,setLoading] = useState(true);
  const [selectedDraft,setSelectedDraft] = useState<RecordRow|null>(null);
  const [ranked,setRanked] = useState(false);
  const [batch,setBatch] = useState<BatchProgress|null>(null);
  const [batchRunning,setBatchRunning] = useState(false);
  const stopBatch=useRef(false);
  const abortBatch=useRef<AbortController|null>(null);
  const mounted=useRef(true);
  useEffect(()=>{mounted.current=true;return ()=>{mounted.current=false;stopBatch.current=true;abortBatch.current?.abort();};},[]);
  const runBatch=async()=>{
    if(batchRunning || abortBatch.current || !records.length) return;
    stopBatch.current=false;
    const controller=new AbortController();abortBatch.current=controller;
    const state:BatchProgress={total:records.length,processed:0,succeeded:0,failed:0,skipped:0,current:'',failures:[],stopped:false};
    const seen=new Set<number>();
    const publish=()=>{if(mounted.current)setBatch({...state,failures:[...state.failures]});};
    setBatchRunning(true);publish();
    for(const row of records){
      if(stopBatch.current){state.stopped=true;break;}
      state.current=row.company_name||row.founder_name||'Contact';publish();
      if(!row.contact_id || seen.has(row.contact_id)){
        state.skipped++;state.processed++;
        state.failures.push(`${state.current}: skipped (missing or duplicate contact).`);publish();continue;
      }
      seen.add(row.contact_id);
      try {
        const generated=await fetch(`/api/contacts/${row.contact_id}/drafts`,{method:'POST',signal:controller.signal});
        const draft=await generated.json();
        if(!generated.ok) throw new Error(draft.detail||'Draft generation failed.');
        const captured=await fetch(`/api/drafts/${draft.id}/test-send`,{method:'POST',signal:controller.signal});
        const result=await captured.json();
        if(!captured.ok) throw new Error(result.detail||'Mailpit capture failed.');
        state.succeeded++;
      } catch(error) {
        if(controller.signal.aborted){state.stopped=true;break;}
        state.failed++;state.failures.push(`${state.current}: ${error instanceof Error?error.message:'Unexpected error.'}`);
        // A shared failure such as unavailable Ollama, Mailpit, or a missing profile
        // should not trigger the same failing request for every remaining company.
        state.stopped=true;stopBatch.current=true;
      }
      state.processed++;publish();
    }
    state.current='';publish();
    if(mounted.current)setBatchRunning(false);
    abortBatch.current=null;
  };
  useEffect(()=>{
    let active=true;
    const refresh=async()=>{
      try {
        const response=await fetch(`/api/verification?sort=${ranked?'rank':'name'}`,{cache:'no-store'});
        if(!response.ok) throw new Error('Unable to read sample_companies.json. Check that it contains valid JSON.');
        const data=await response.json();
        if(active){setRecords(data);setError(response.headers.get('X-Import-Warning')||'');}
      } catch(e) {if(active)setError(e instanceof Error?e.message:'Unable to load verification data.');}
      finally {if(active)setLoading(false);}
    };
    refresh();
    const timer=setInterval(refresh,10000);
    return ()=>{active=false;clearInterval(timer);};
  },[ranked]);
  return <><div className="eyebrow"><CheckCircle2 size={14}/> VERIFICATION EVIDENCE</div><h1>Verify your contacts<span className="orange">.</span></h1><p className="subtitle">Review deliverability and identity evidence separately. Data refreshes automatically every 10 seconds.</p><div className="section-top"><div><h2 className="section-title">Company records <span>{records.length}</span></h2><p>{ranked?"Ranked by identity, then deliverability. Ties are alphabetical.":"Scores reflect your supplied results; they are not live verification checks."}</p></div><div className="verification-actions"><button type="button" className={ranked?"primary":"secondary"} aria-pressed={ranked} onClick={()=>setRanked(!ranked)}><ArrowDownWideNarrow size={16}/>{ranked?"Ranked · Reset":"Rank"}</button><button type="button" className="primary" disabled={batchRunning||!records.length} onClick={runBatch}><Mail size={16}/>{batchRunning?"Generating…":"Generate & test all"}</button></div></div>{batch&&<div className="batch-panel" role="status" aria-live="polite"><div className="batch-heading"><div><strong>{batchRunning?`Processing ${batch.processed + 1} of ${batch.total}`:batch.stopped?"Batch stopped":"Batch complete"}</strong><p>{batch.succeeded} captured · {batch.failed} failed · {batch.skipped} skipped{batch.current?` · ${batch.current}`:""}</p><p>Messages are captured in Mailpit only; no founder emails are sent.</p></div>{batchRunning?<button type="button" className="secondary" onClick={()=>{stopBatch.current=true;}}>Stop after current</button>:<a href="http://localhost:8025" target="_blank" rel="noreferrer">Open Mailpit</a>}</div>{batch.failures.length>0&&<details><summary>View failures and skipped records</summary>{batch.failures.map((message,index)=><p key={index}>{message}</p>)}</details>}</div>}{error&&<div className="verification-error" role="alert">{error} Saved results may be out of date.</div>}<div className="table-wrap">{loading?<div className="empty">Loading verification data…</div>:records.length?<table><thead><tr><th>COMPANY NAME</th><th>FOUNDER NAME</th><th>EMAIL ADDRESS</th><th>DELIVERABILITY SCORE</th><th>IDENTITY ACCURACY SCORE</th><th>EMAIL DRAFT</th></tr></thead><tbody>{records.map((row)=><tr key={row.id}><td><strong>{row.company_name||'Unavailable'}</strong></td><td>{row.founder_name||'Unavailable'}</td><td>{row.email_address||'Unavailable'}</td><td><Score value={row.deliverability_score}/></td><td><Score value={row.identity_accuracy_score}/></td><td>{row.email_draft?<button className="draft-view-button" onClick={()=>setSelectedDraft(row)}>View draft</button>:<span className="muted">No draft yet</span>}</td></tr>)}</tbody></table>:<div className="empty"><h3>No company records yet</h3><p>Add company and founder records to sample_companies.json.</p></div>}</div><p className="verification-note">Each source marked found or verified contributes one third. This score reflects reported source statuses and does not prove email ownership.</p>{selectedDraft&&<DraftDialog record={selectedDraft} onClose={()=>setSelectedDraft(null)}/>}</>;
}
