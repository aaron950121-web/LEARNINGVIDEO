import React,{useState} from 'react';

export default function NotesEditor({video,note,onSave}) {
  const draftKey='step-learning:note-draft:'+video.id;
  const [text,setText]=useState(()=>{
    try { return localStorage.getItem(draftKey) ?? note?.text ?? ''; }
    catch { return note?.text ?? ''; }
  });
  const [savedText,setSavedText]=useState(note?.text||'');
  const [saving,setSaving]=useState(false);
  const [message,setMessage]=useState('');
  const dirty=text!==savedText;
  function edit(value) {
    setText(value);
    try {
      localStorage.setItem(draftKey,value);
      setMessage('草稿已保留在這個瀏覽器，請按儲存筆記。');
    } catch { setMessage('草稿無法保留，離開前請先儲存筆記。'); }
  }
  async function save(value=text) {
    setSaving(true);setMessage('儲存中…');
    try {
      const ok=await onSave(value);
      if (!ok) { setMessage('儲存失敗，文字仍保留，請重試。');return; }
      setText(value);setSavedText(value);
      try { localStorage.removeItem(draftKey); } catch {}
      setMessage(value.trim()?'筆記已儲存。':'筆記已刪除。');
    } catch { setMessage('儲存失敗，文字仍保留，請重試。'); }
    finally { setSaving(false); }
  }
  return <section className="note-editor">
    <h2>學習筆記</h2>
    <p>記下這部影片的重點、練習步驟與待釐清的問題。</p>
    <label htmlFor={'note-'+video.id}>筆記內容</label>
    <textarea id={'note-'+video.id} value={text} onChange={e=>edit(e.target.value)}
      disabled={saving} maxLength={20000} rows={9} placeholder="例如：03:20 運球練習步驟…"/>
    <div className="note-actions">
      <button className="primary" disabled={saving||!dirty||!text.trim()} onClick={()=>save()}>儲存筆記</button>
      {note?.text&&<button className="chip" disabled={saving} onClick={()=>{
        if(window.confirm('確定刪除這部影片的筆記？'))save('');
      }}>刪除筆記</button>}
      <small>{text.length.toLocaleString()} / 20,000 字{dirty?' · 尚未儲存':''}</small>
    </div>
    <p role="status">{message|| (note?.updatedAt?'上次儲存：'+new Date(note.updatedAt).toLocaleString():'筆記只儲存在本機。')}</p>
  </section>;
}
