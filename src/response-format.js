// A deliberately small Markdown subset. Raw HTML, links and embedded media are text.
const escapeHTML=(text)=>String(text).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function inline(text){
  let output='',end=0;
  for(const match of text.matchAll(/`([^`\n]+)`|\*\*([^*\n]+)\*\*/g)){
    output+=escapeHTML(text.slice(end,match.index));
    output+=match[1]!=null?`<code>${escapeHTML(match[1])}</code>`:`<strong>${escapeHTML(match[2])}</strong>`;
    end=match.index+match[0].length;
  }
  return output+escapeHTML(text.slice(end));
}
export function formatResponse(text,format='text'){
  if(format==='json')return `<pre><code>${escapeHTML(text)}</code></pre>`;
  const lines=String(text).replace(/\r\n?/g,'\n').split('\n');
  let html='',paragraph=[],list=null,code=null;
  const flushParagraph=()=>{if(paragraph.length){html+='<p>'+paragraph.map(inline).join('<br>')+'</p>';paragraph=[];}};
  const closeList=()=>{if(list){html+=`</${list}>`;list=null;}};
  for(const line of lines){
    if(code!==null){
      if(/^\s*```\s*$/.test(line)){html+='<pre><code>'+escapeHTML(code.join('\n'))+'</code></pre>';code=null;}
      else code.push(line);
      continue;
    }
    if(/^\s*```[^`]*$/.test(line)){flushParagraph();closeList();code=[];continue;}
    if(!line.trim()){flushParagraph();closeList();continue;}
    const heading=line.match(/^#{1,6}\s+(.+)$/);
    if(heading){flushParagraph();closeList();html+='<h3>'+inline(heading[1])+'</h3>';continue;}
    const item=line.match(/^\s*(?:(\d+)[.)]|([-*]))\s+(.+)$/);
    if(item){
      flushParagraph();const kind=item[1]?'ol':'ul';
      if(list!==kind){closeList();list=kind;html+=kind==='ol'?`<ol start="${Number(item[1]) || 1}">`:'<ul>';}
      html+='<li>'+inline(item[3])+'</li>';continue;
    }
    closeList();paragraph.push(line);
  }
  flushParagraph();closeList();
  if(code!==null)html+='<pre><code>'+escapeHTML(code.join('\n'))+'</code></pre>';
  return html;
}
