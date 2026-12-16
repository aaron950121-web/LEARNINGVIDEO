import React,{useState} from 'react';
import {Star} from 'lucide-react';
const labels=['','不滿意','普通以下','普通','推薦','非常推薦'];
export default function StarRating({value=0,onSave}){
 const [hover,Hover]=useState(0),[busy,Busy]=useState(false),[message,Message]=useState('');
 async function rate(stars){
  Busy(true);Message('儲存中…');
  try{const ok=await onSave(stars);Message(ok?'評分已儲存':'評分儲存失敗，請再試一次。');}
  catch{Message('評分儲存失敗，請再試一次。');}
  finally{Busy(false);}
 }
 return <div className="star-rating"><h3>星級評分</h3><p>這部影片對你的學習有幫助嗎？</p>
  <div className="rating-options" role="group" aria-label="影片星級評分" onMouseLeave={()=>Hover(0)}>
   {[1,2,3,4,5].map(star=><button key={star} type="button" className="rating-star" disabled={busy} aria-label={`${star} 星：${labels[star]}`} aria-pressed={value===star} onMouseEnter={()=>Hover(star)} onFocus={()=>Hover(star)} onBlur={()=>Hover(0)} onClick={()=>rate(star)}><Star size={30} fill={star<=(hover||value)?'currentColor':'none'}/></button>)}
  </div><small>{value?`你的評分：${value} / 5 星 · ${labels[value]}`:'尚未評分'}{value>0&&<button className="chip" disabled={busy} onClick={()=>rate(0)}>清除評分</button>}</small>
  <small role="status">{message}</small>
 </div>;
}
