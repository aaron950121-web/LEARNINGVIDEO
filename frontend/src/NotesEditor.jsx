import React,{useEffect,useRef,useState} from 'react';
import {useEditor,EditorContent} from '@tiptap/react';
import StarterKit from '@tiptap/starter-kit';
import {TextStyle,Color} from '@tiptap/extension-text-style';
import Highlight from '@tiptap/extension-highlight';
import {TableKit} from '@tiptap/extension-table';
import ImageExtension from '@tiptap/extension-image';
import Superscript from '@tiptap/extension-superscript';
import Subscript from '@tiptap/extension-subscript';
import CharacterCount from '@tiptap/extension-character-count';
import {Bold,Italic,Underline,Strikethrough,List,ListOrdered,Quote,Code2,Table,Link,Image,Minus,Undo2,Redo2,RemoveFormatting,Superscript as SupIcon,Subscript as SubIcon,IndentIncrease,IndentDecrease} from 'lucide-react';
import {initialNote,plainDocument,safeWebURL} from './noteFormat.js';

export default function NotesEditor({video,note,onSave}){
 const draftKey='step-learning:note-draft:'+video.id;
 const original=useRef(initialNote(note,draftKey));
 const [saved,setSaved]=useState(JSON.stringify(note?.content||plainDocument(note?.text||'')));
 const [saving,Saving]=useState(false),[message,Message]=useState('');
 const editor=useEditor({
  extensions:[StarterKit.configure({link:{openOnClick:false,protocols:['http','https'],HTMLAttributes:{rel:'noopener noreferrer',target:'_blank'}}}),TextStyle,Color,Highlight.configure({multicolor:true}),TableKit,ImageExtension.configure({allowBase64:false}),Superscript,Subscript,CharacterCount.configure({limit:20000})],
  content:original.current,shouldRerenderOnTransaction:true,
  editorProps:{attributes:{id:'note-'+video.id,role:'textbox','aria-label':'筆記內容','aria-multiline':'true',class:'rich-note-content'}},
  onUpdate:({editor})=>{
   try{localStorage.setItem(draftKey,JSON.stringify({version:2,content:editor.getJSON()}));Message('草稿已保留，請按儲存筆記。');}
   catch{Message('草稿無法保留，請儲存筆記。');}
  }
 });
 useEffect(()=>{editor?.setEditable(!saving,false);},[editor,saving]);
 if(!editor)return <section className="note-editor">載入筆記編輯器…</section>;
 const dirty=JSON.stringify(editor.getJSON())!==saved;
 async function save(remove=false){
  const content=remove?plainDocument(''):editor.getJSON();
  const text=remove?'':editor.getText({blockSeparator:'\n'});
  Saving(true);Message('儲存中…');
  try{
   const ok=await onSave(text,remove?null:content);
   if(!ok){Message('儲存失敗，草稿仍保留，請重試。');return;}
   if(remove)editor.commands.setContent(content,{emitUpdate:false});
   setSaved(JSON.stringify(editor.getJSON()));
   try{localStorage.removeItem(draftKey);}catch{}
   Message(remove?'筆記已刪除。':'筆記已儲存。');
  }catch{Message('儲存失敗，草稿仍保留，請重試。');}
  finally{Saving(false);}
 }
 function insertURL(image=false){
  const raw=window.prompt(image?'圖片網址（https://…）':'連結網址（https://…）；留空可移除連結',image?'':editor.getAttributes('link').href||'https://');
  if(raw===null)return;
  if(!raw.trim()&&!image){editor.chain().focus().extendMarkRange('link').unsetLink().run();return;}
  const url=safeWebURL(raw.trim());
  if(!url){Message('請輸入有效的 http 或 https 網址。');return;}
  if(image)editor.chain().focus().setImage({src:url,alt:'筆記圖片'}).run();
  else editor.chain().focus().extendMarkRange('link').setLink({href:url}).run();
 }
 function tool(label,Icon,action,active=false,disabled=false){
  return <button key={label} type="button" title={label} aria-label={label} aria-pressed={active} disabled={saving||disabled} className={'note-tool '+(active?'active':'')} onMouseDown={event=>event.preventDefault()} onClick={action}><Icon size={18}/></button>;
 }
 return <section className="note-editor"><h2>學習筆記</h2><p>記下重點、列出練習步驟，也可以加入連結、圖片或表格。</p>
  <label htmlFor={'note-'+video.id}>筆記內容</label>
  <div className="rich-note-editor">
   <div className="note-toolbar" role="toolbar" aria-label="筆記格式工具列">
    {tool('清除格式',RemoveFormatting,()=>editor.chain().focus().unsetAllMarks().clearNodes().run())}
    <select aria-label="段落格式" disabled={saving} value={editor.isActive('heading')?String(editor.getAttributes('heading').level):'paragraph'} onChange={e=>e.target.value==='paragraph'?editor.chain().focus().setParagraph().run():editor.chain().focus().setHeading({level:Number(e.target.value)}).run()}><option value="paragraph">內文</option><option value="1">標題 1</option><option value="2">標題 2</option><option value="3">標題 3</option></select>
    {tool('粗體',Bold,()=>editor.chain().focus().toggleBold().run(),editor.isActive('bold'))}
    {tool('斜體',Italic,()=>editor.chain().focus().toggleItalic().run(),editor.isActive('italic'))}
    {tool('底線',Underline,()=>editor.chain().focus().toggleUnderline().run(),editor.isActive('underline'))}
    {tool('刪除線',Strikethrough,()=>editor.chain().focus().toggleStrike().run(),editor.isActive('strike'))}
    <label className="note-color" title="文字顏色">A<input type="color" aria-label="文字顏色" disabled={saving} value={editor.getAttributes('textStyle').color||'#4689cf'} onChange={e=>editor.chain().focus().setColor(e.target.value).run()}/></label>
    <label className="note-color" title="螢光標記">▰<input type="color" aria-label="螢光標記顏色" disabled={saving} value={editor.getAttributes('highlight').color||'#ffe08a'} onChange={e=>editor.chain().focus().setHighlight({color:e.target.value}).run()}/></label>
    {tool('項目符號清單',List,()=>editor.chain().focus().toggleBulletList().run(),editor.isActive('bulletList'))}
    {tool('編號清單',ListOrdered,()=>editor.chain().focus().toggleOrderedList().run(),editor.isActive('orderedList'))}
    {tool('引用',Quote,()=>editor.chain().focus().toggleBlockquote().run(),editor.isActive('blockquote'))}
    {tool('程式碼區塊',Code2,()=>editor.chain().focus().toggleCodeBlock().run(),editor.isActive('codeBlock'))}
    {tool('插入表格',Table,()=>editor.chain().focus().insertTable({rows:3,cols:3,withHeaderRow:true}).run())}
    {tool('插入或編輯連結',Link,()=>insertURL(),editor.isActive('link'))}
    {tool('插入圖片網址',Image,()=>insertURL(true))}
    {tool('分隔線',Minus,()=>editor.chain().focus().setHorizontalRule().run())}
    {tool('增加清單縮排',IndentIncrease,()=>editor.chain().focus().sinkListItem('listItem').run(),false,!editor.can().sinkListItem('listItem'))}
    {tool('減少清單縮排',IndentDecrease,()=>editor.chain().focus().liftListItem('listItem').run(),false,!editor.can().liftListItem('listItem'))}
    {tool('上標',SupIcon,()=>editor.chain().focus().toggleSuperscript().run(),editor.isActive('superscript'))}
    {tool('下標',SubIcon,()=>editor.chain().focus().toggleSubscript().run(),editor.isActive('subscript'))}
    {tool('復原',Undo2,()=>editor.chain().focus().undo().run(),false,!editor.can().undo())}
    {tool('重做',Redo2,()=>editor.chain().focus().redo().run(),false,!editor.can().redo())}
   </div>
   {editor.isActive('table')&&<div className="table-tools"><button className="chip" disabled={saving} onClick={()=>editor.chain().focus().addRowAfter().run()}>新增列</button><button className="chip" disabled={saving} onClick={()=>editor.chain().focus().addColumnAfter().run()}>新增欄</button><button className="chip" disabled={saving} onClick={()=>editor.chain().focus().deleteRow().run()}>刪除列</button><button className="chip" disabled={saving} onClick={()=>editor.chain().focus().deleteColumn().run()}>刪除欄</button><button className="chip" disabled={saving} onClick={()=>editor.chain().focus().deleteTable().run()}>移除表格</button></div>}
   <EditorContent editor={editor}/>
  </div>
  <div className="note-actions"><button className="primary" disabled={saving||!dirty||editor.isEmpty} onClick={()=>save()}>儲存筆記</button>
   {(note?.text||note?.content)&&<button className="chip" disabled={saving} onClick={()=>{if(window.confirm('確定刪除這部影片的筆記？'))save(true);}}>刪除筆記</button>}
   <small>{editor.storage.characterCount.characters().toLocaleString()} / 20,000 字{dirty?' · 尚未儲存':''}</small>
  </div><p role="status">{message||(note?.updatedAt?'上次儲存：'+new Date(note.updatedAt).toLocaleString():'筆記只儲存在本機。')}</p>
 </section>;
}
