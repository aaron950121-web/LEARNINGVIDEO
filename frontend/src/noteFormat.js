export function plainDocument(text=''){
 return {type:'doc',content:text.split('\n').map(line=>({type:'paragraph',...(line?{content:[{type:'text',text:line}]}:{})}))};
}
export function initialNote(note,draftKey){
 try{
  const raw=localStorage.getItem(draftKey);
  if(raw!==null){
   try{const data=JSON.parse(raw);if(data?.version===2&&data.content?.type==='doc')return data.content;}catch{}
   return plainDocument(raw);
  }
 }catch{}
 return note?.content?.type==='doc'?note.content:plainDocument(note?.text||'');
}
export function safeWebURL(raw){
 try{const url=new URL(raw);return ['https:','http:'].includes(url.protocol)?url.href:null;}catch{return null;}
}
