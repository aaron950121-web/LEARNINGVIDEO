import React,{useEffect,useRef,useState} from 'react';

let apiPromise;
function playerAPI(){
 if(window.YT?.Player)return Promise.resolve(window.YT);
 if(!apiPromise)apiPromise=new Promise((resolve,reject)=>{
  const script=document.createElement('script');
  const timeout=setTimeout(()=>{apiPromise=null;reject(Error('播放器連線逾時'));},20000);
  const previous=window.onYouTubeIframeAPIReady;
  window.onYouTubeIframeAPIReady=()=>{clearTimeout(timeout);resolve(window.YT);previous?.();};
  script.src='https://www.youtube.com/iframe_api';
  script.onerror=()=>{clearTimeout(timeout);apiPromise=null;reject(Error('無法連接播放器'));};
  document.head.appendChild(script);
 });
 return apiPromise;
}
export function timeLabel(seconds){
 const n=Math.max(0,Math.floor(Number(seconds)||0));
 return n>=3600?`${Math.floor(n/3600)}:${String(Math.floor(n/60)%60).padStart(2,'0')}:${String(n%60).padStart(2,'0')}`:`${Math.floor(n/60)}:${String(n%60).padStart(2,'0')}`;
}
export function storedProgress(id,saved){
 try{
  const local=JSON.parse(localStorage.getItem('step-learning:progress:'+id)||'null');
  return local&&(!saved||local.updatedAt>saved.updatedAt)?local:saved;
 }catch{return saved;}
}
export default function VideoPlayer({video,progress,onProgress}){
 const host=useRef(null),player=useRef(null),callback=useRef(onProgress);
 callback.current=onProgress;
 const initial=useRef(storedProgress(video.id,progress));
 const [position,Position]=useState(initial.current?.position||0),[duration,Duration]=useState(initial.current?.duration||video.minutes*60||0),[ready,Ready]=useState(false),[error,ErrorText]=useState(''),[saved,Saved]=useState('');
 useEffect(()=>{
  let disposed=false,instance=null,lastSave=0,sampled=false;
  // The SDK owns this child node; React owns only its enclosing container.
  const mount=document.createElement('div');host.current.appendChild(mount);
  function sample(force=false){
   if(!instance?.getCurrentTime||!sampled)return;
   const total=Number(instance.getDuration()),current=Number(instance.getCurrentTime());
   if(!Number.isFinite(total)||total<=0||!Number.isFinite(current))return;
   const value={position:Math.min(total,Math.max(0,current)),duration:total,updatedAt:new Date().toISOString()};
   if(!disposed){Position(value.position);Duration(total);}
   try{localStorage.setItem('step-learning:progress:'+video.id,JSON.stringify(value));}catch{}
   if(force||Date.now()-lastSave>=10000){
    lastSave=Date.now();
    Promise.resolve(callback.current(video.id,value)).then(ok=>{if(!disposed)Saved(ok?'進度已儲存':'尚未同步，已保留於此瀏覽器');}).catch(()=>{if(!disposed)Saved('進度同步失敗，請稍後重試');});
   }
  }
  playerAPI().then(YT=>{
   if(disposed)return;
   instance=new YT.Player(mount,{
    host:'https://www.youtube-nocookie.com',videoId:video.id,
    playerVars:{playsinline:1,origin:window.location.origin,start:Math.floor(initial.current?.position||0)},
    events:{
     onReady:()=>{if(!disposed){player.current=instance;Ready(true);}},
     onStateChange:event=>{
      if(disposed)return;
      if(event.data===YT.PlayerState.PLAYING)sampled=true;
      if(sampled)sample(event.data===YT.PlayerState.PAUSED||event.data===YT.PlayerState.ENDED);
     },
     onError:()=>{if(!disposed)ErrorText('YouTube 暫時無法播放這部影片，觀看進度尚無法更新。');}
    }
   });
  }).catch(()=>{if(!disposed)ErrorText('無法連接 YouTube 播放器，請重新整理後再試。');});
  const timer=setInterval(()=>sample(),1000);
  const flush=()=>sample(true);
  const visibility=()=>{if(document.visibilityState==='hidden')flush();};
  window.addEventListener('pagehide',flush);document.addEventListener('visibilitychange',visibility);
  return()=>{
   disposed=true;clearInterval(timer);flush();
   window.removeEventListener('pagehide',flush);document.removeEventListener('visibilitychange',visibility);
   instance?.destroy();player.current=null;mount.remove();
  };
 },[video.id]);
 const percent=duration?Math.min(100,Math.round(position/duration*100)):0;
 return <div className="video-player-block"><div className="player" ref={host}/>
  <div className="watch-progress"><label htmlFor={'progress-'+video.id}>播放進度 · {percent}%</label>
   <input id={'progress-'+video.id} aria-label="影片播放進度" type="range" min="0" max={duration||1} step="1" value={Math.min(position,duration||1)} disabled={!ready||!duration} onChange={event=>{const value=Number(event.target.value);Position(value);player.current?.seekTo(value,true);}}/>
   <small>{timeLabel(position)} / {timeLabel(duration)}{initial.current?.position>0?' · 已接續上次位置':''}</small>
   <small role="status">{error||saved||'播放後自動記錄進度，也可以拖曳進度條跳轉。'}</small>
  </div>
 </div>;
}
