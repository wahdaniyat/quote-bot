import MENU from "./menu.json";
const rows=(b,n)=>{const r=[];for(let i=0;i<b.length;i+=n)r.push(b.slice(i,i+n));return r};
const kbStyles=p=>({inline_keyboard:[[{text:"✨ تصميم جديد (ذكاء اصطناعي)",callback_data:`n:${p}:amiri`}]].concat(rows(MENU.styles.map(s=>({text:s.n,callback_data:`s:${p}:${s.id}`})),2))});
const kbFonts=(p,s)=>({inline_keyboard:rows(MENU.fonts.map(f=>({text:f.n,callback_data:`f:${p}:${s}:${f.id}`})),3).concat([[{text:"« الستايلات",callback_data:`p:${p}`}]])});
async function tg(env,m,p){return fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/${m}`,{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify(p)})}
async function dispatch(env,u){
  return fetch(`https://api.github.com/repos/${env.REPO}/dispatches`,{method:"POST",headers:{"authorization":`Bearer ${env.GH_TOKEN}`,"accept":"application/vnd.github+json","user-agent":"quote-bot-worker","content-type":"application/json"},body:JSON.stringify({event_type:"tg",client_payload:{update:JSON.stringify(u)}})});
}
async function handle(env,u){
  if(u.inline_query){const q=u.inline_query,t=(q.query||"").trim();
    if(t.startsWith("c ")){const f=t.slice(2).trim();await tg(env,"answerInlineQuery",{inline_query_id:q.id,cache_time:0,is_personal:true,results:[{type:"photo",id:"1",photo_file_id:f}]});}
    else await tg(env,"answerInlineQuery",{inline_query_id:q.id,cache_time:60,results:[]});
    return;}
  if(u.message){
    const m=u.message,t=m.text||"",chat=m.chat.id;
    if(t.startsWith("/start p_")){const pid=parseInt(t.split("p_")[1]);if(pid)await tg(env,"sendMessage",{chat_id:chat,text:"اختار الستايل:",reply_markup:kbStyles(pid)});}
    else if(t.startsWith("/start"))await tg(env,"sendMessage",{chat_id:chat,text:"أهلًا! اضغط «شارك الاقتباس» تحت أي منشور في القناة."});
  }else if(u.callback_query){
    const q=u.callback_query,a=(q.data||"").split(":"),chat=q.message.chat.id;
    if(a[0]==="p"){await tg(env,"answerCallbackQuery",{callback_query_id:q.id});await tg(env,"sendMessage",{chat_id:chat,text:"اختار الستايل:",reply_markup:kbStyles(a[1])});}
    else if(a[0]==="s"){await tg(env,"answerCallbackQuery",{callback_query_id:q.id});await tg(env,"sendMessage",{chat_id:chat,text:"اختار الخط:",reply_markup:kbFonts(a[1],a[2])});}
    else if("fng".includes(a[0])){
      await tg(env,"answerCallbackQuery",{callback_query_id:q.id,text:"⏳ جاري التصميم، حوالي دقيقة"});
      await tg(env,"sendChatAction",{chat_id:chat,action:"upload_photo"});
      const r=await dispatch(env,u);
      if(!r.ok)await tg(env,"sendMessage",{chat_id:chat,text:"حصلت مشكلة مؤقتة، جرّب تاني بعد شوية."});
    }
  }
}
export default{async fetch(req,env,ctx){
  if(req.method!=="POST")return new Response("ok");
  if(req.headers.get("X-Telegram-Bot-Api-Secret-Token")!==env.WEBHOOK_SECRET)return new Response("no",{status:403});
  const u=await req.json();
  ctx.waitUntil(handle(env,u).catch(()=>{}));
  return new Response("ok");
}};
