import React,{useEffect,useState,useRef} from 'react';
export default function VideoSummary({video}) {
 const [summary,S]=useState(null),[error,E]=useState(''),[busy,B]=useState(false),[generating,G]=useState(false),[elapsed,Time]=useState(0);
 const active=useRef(null);
 useEffect(()=>{
  if(!generating)return;
  const start=Date.now();Time(0);
  const timer=setInterval(()=>Time(Math.floor((Date.now()-start)/1000)),1000);
  return()=>clearInterval(timer);
 },[generating]);
 useEffect(()=>{
  const controller=new AbortController();active.current=controller;S(null);E('');B(true);
  fetch('/api/videos/'+encodeURIComponent(video.id)+'/summary',{signal:controller.signal})
   .then(async r=>{const d=await r.json();if(!r.ok)throw Error(d.detail||'摘要暫時無法載入');return d;})
   .then(d=>{if(!controller.signal.aborted)S(d);}).catch(e=>{if(!controller.signal.aborted)E(e.message);})
   .finally(()=>{if(!controller.signal.aborted)B(false);});
  return()=>active.current?.abort();
 },[video.id]);
 async function generate(){
  active.current?.abort();const controller=new AbortController();active.current=controller;B(true);G(true);E('');
  try{const r=await fetch('/api/videos/'+encodeURIComponent(video.id)+'/summary',{method:'POST',signal:controller.signal});const d=await r.json();if(!r.ok)throw Error(d.detail||'摘要產生失敗');if(!controller.signal.aborted)S(d);}
  catch(e){if(!controller.signal.aborted)E(e.message);}
  finally{if(!controller.signal.aborted){B(false);G(false);}}
 }
 return <section className="video-summary"><h2>影片內容摘要</h2>
 {busy?<p role="status">{generating?`正在分析影片內容… 已等待 ${elapsed} 秒`:'正在讀取已儲存的摘要…'}{generating&&<small>首次需要讀取影片並整理內容，長影片可能更久。你可以先播放影片；完成後摘要會自動顯示並儲存。</small>}</p>:summary?.status==='complete'?<>
 <small>根據影片影音內容由 AI 整理，可能有誤，請以原影片為準。</small>
 <p className="note-preview">{summary.overview}</p><h3>影片重點</h3><ul>{summary.points.map((p,i)=><li key={i}>{p}</li>)}</ul>
 {summary.takeaway&&<><h3>看完可以學會</h3><p>{summary.takeaway}</p></>}
 </>:<><p>{summary?.message||'尚未產生影片內容摘要。'}</p>{summary?.status!=='not_configured'&&<><small>會交由 AI 分析這部公開影片，使用獨立的 AI 額度；已產生的摘要保留七天。</small><button className="chip" onClick={generate}>產生內容摘要</button></>}</>}
 {error&&<p role="alert">{error}</p>}
 </section>;
}
