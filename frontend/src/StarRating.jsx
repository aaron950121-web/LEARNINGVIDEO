import React,{useState} from 'react';
import {Star} from 'lucide-react';
const labels=['','不滿意','普通以下','普通','推薦','非常推薦'];
export default function StarRating({value=0,onSave,compact=false}){
 const [hover,Hover]=useState(0),[busy,Busy]=useState(false),[message,Message]=useState('');
 async function rate(stars){
  Busy(true);Message('儲存中…');
  try{const ok=await onSave(stars);Message(ok?(stars?'評分已儲存':'尚未評分'):'評分儲存失敗，請再試一次。');}
  catch{Message('評分儲存失敗，請再試一次。');}
  finally{Busy(false);}
 }
 return <div className={"star-rating"+(compact?" compact-rating":"")}>
  <div className="rating-options" role="group" aria-label="影片星級評分" onMouseLeave={()=>Hover(0)}>
   {[1,2,3,4,5].map(star=><button key={star} type="button" className="rating-star" disabled={busy} aria-label={`${star} 星：${labels[star]}`} aria-pressed={value===star} onMouseEnter={()=>Hover(star)} onFocus={()=>Hover(star)} onBlur={()=>Hover(0)} title={`${star} 星`} onClick={()=>rate(star)}><Star size={30} fill={star<=(hover||value)?'currentColor':'none'}/></button>)}
  </div><small role="status">{message||(value?'評分已儲存':'尚未評分')}</small>{value>0&&<button type="button" className="chip" disabled={busy} onClick={()=>rate(0)}>清除評分</button>}
 </div>;
}
