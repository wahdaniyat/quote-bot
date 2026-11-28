"""Quote-card bot for @wahdaniyat (v2, manifest-driven). Long polling, SQLite, Chromium render. Stdlib only.
Flow: share button -> /start p_<id> -> choose style -> choose font -> card (random background)
+ buttons: change background / change font / change style.
Token is read from the file in BOT_TOKEN_FILE (never logged). Nothing is posted to the channel
unless AUTO_BUTTON=1 (adds the share button to NEW posts only, via editMessageReplyMarkup)."""
import os, json, sqlite3, time, tempfile, urllib.request, uuid
import render_lib as R, smart, cf_gen, json as _j, shutil
TOKEN=open(os.environ["BOT_TOKEN_FILE"]).read().strip()
API=f"https://api.telegram.org/bot{TOKEN}/"
CHANNEL=os.environ.get("CHANNEL","@wahdaniyat")
AUTO=os.environ.get("AUTO_BUTTON")=="1"
db=sqlite3.connect("posts.db"); db.execute("create table if not exists posts(id integer primary key, text text)")
STYLES=R.load_styles(); SID={s["id"]:s for s in STYLES}
LAST={}   # user -> last render time (throttle)
def call(m,**p):
    r=urllib.request.urlopen(urllib.request.Request(API+m,json.dumps(p).encode(),{"Content-Type":"application/json"}),timeout=70)
    return json.load(r)["result"]
def send_photo(chat,path,markup,caption=None):
    b=uuid.uuid4().hex; body=b""
    fields={"chat_id":str(chat),"reply_markup":json.dumps(markup)}
    if caption: fields["caption"]=caption
    for k,v in fields.items():
        body+=f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body+=f'--{b}\r\nContent-Disposition: form-data; name="photo"; filename="q.png"\r\nContent-Type: image/png\r\n\r\n'.encode()+open(path,"rb").read()+f"\r\n--{b}--\r\n".encode()
    res=json.load(urllib.request.urlopen(urllib.request.Request(API+"sendPhoto",body,{"Content-Type":"multipart/form-data; boundary="+b}),timeout=60))["result"]
    try:
        fid=res["photo"][-1]["file_id"]
        kb=markup["inline_keyboard"]; kb[-1]=[{"text":"📤 شارك الكارت","switch_inline_query":"c "+fid}]
        call("editMessageReplyMarkup",chat_id=chat,message_id=res["message_id"],reply_markup={"inline_keyboard":kb})
    except Exception as e: print("share-btn err",type(e).__name__,flush=True)
def rows(btns,n): return [btns[i:i+n] for i in range(0,len(btns),n)]
def kb_styles(pid): return {"inline_keyboard":[[{"text":"✨ تصميم جديد (ذكاء اصطناعي)","callback_data":f"n:{pid}:amiri"}]]+rows([{"text":s["name_ar"],"callback_data":f"s:{pid}:{s['id']}"} for s in STYLES],2)}
def kb_fonts(pid,sid): return {"inline_keyboard":rows([{"text":f["name_ar"],"callback_data":f"f:{pid}:{sid}:{f['id']}"} for f in R.FONTS],3)+[[{"text":"« الستايلات","callback_data":f"p:{pid}"}]]}
def kb_card(pid,sid,fid,bg): return {"inline_keyboard":[[{"text":"🔄 خلفية تانية","callback_data":f"g:{pid}:{sid}:{fid}:{bg}"},{"text":"🔤 غيّر الخط","callback_data":f"s:{pid}:{sid}"}],[{"text":"🎨 غيّر الستايل","callback_data":f"p:{pid}"},{"text":"✨ تصميم جديد","callback_data":f"n:{pid}:{fid}"}],[{"text":"📤 شارك الكارت","url":"https://t.me/share/url?url=https%3A%2F%2Ft.me%2Fwahdaniyat%2F"+str(pid)+"&text=%D9%85%D8%B3%D9%88%D9%91%D8%AF%D8%A9%20%D8%A5%D9%86%D8%B3%D8%A7%D9%86"}]]}
MOODAR={'sad':'حزن','patience':'صبر','hope':'أمل','love':'حب','pride':'عزة','wisdom':'حكمة','faith':'إيمان'}
def cap(pid,sid,fid,bg,ai=None,mood=None):
    fn=([f['name_ar'] for f in R.FONTS if f['id']==fid] or [fid])[0]
    L=['اختياراتك لهذا الكارت:']
    if ai: L.append('✨ تصميم جديد بالذكاء الاصطناعي'+(f' (مزاج النص: {MOODAR[mood]})' if mood in MOODAR else ''))
    else:
        st=SID.get(sid); L.append('🎨 الستايل: '+(st.get('name_ar') or sid)); L.append(f'🖼 الخلفية: من المكتبة رقم {int(bg)+1}')
    L.append('🔤 الخط: '+fn); L.append(f'📝 المنشور رقم {pid}')
    return '\n'.join(L)
def post_text(pid):
    r=db.execute("select text from posts where id=?",(int(pid),)).fetchone(); return r[0] if r else None
def card(chat,uid,pid,sid,fid,prev_bg=None):
    t=post_text(pid); st=SID.get(sid)
    if not t or not st: call("sendMessage",chat_id=chat,text="مقدرتش ألاقي المنشور ده."); return
    if time.time()-LAST.get(uid,0)<3: return
    LAST[uid]=time.time(); bg=R.random_bg(st,prev_bg)
    out=tempfile.mkdtemp()+"/c.png"; R.make(st,bg,fid,t,out)
    send_photo(chat,out,kb_card(pid,sid,fid,bg),cap(pid,sid,fid,bg))
SEEN={}
def new_design(chat,uid,pid,fid):
    t=post_text(pid)
    if not t: return
    if time.time()-LAST.get(uid,0)<3: return
    LAST[uid]=time.time(); d=tempfile.mkdtemp(); st=None
    why=cf_gen.generate(uid,t,d+'/raw.png')
    if why is None and cf_gen.vet(d+'/raw.png'):
        from PIL import Image
        import gen_style; gen_style.prep(d+'/raw.png',d+'/bg.png')
        from PIL import ImageStat
        im=Image.open(d+'/bg.png').convert('RGB'); W,H=im.size
        sc=Image.new('L',(1,H),0)
        for y in range(H):
            k=max(0,(y-int(H*.42))/(H*.30)); sc.putpixel((0,y),int(min(1,k)*215))
        im=Image.composite(Image.new('RGB',im.size,(10,8,6)),im,sc.resize(im.size)); im.save(d+'/bg.png')
        light=False
        st={"id":"gen","_dir":d,"font":{"family":"Amiri","weight":700,"line_height":1.7,"max_px":64,"min_px":34},
            "text":{"color":"#2a211a" if light else "#f6ecd6","shadow":"0 1px 8px rgba(255,255,255,.45)" if light else "0 2px 18px rgba(0,0,0,.85)"},
            "attribution":{"color":"#2a211a" if light else "#f6ecd6","size":30},"signature":{"color":"#2a211a" if light else "#f6ecd6","opacity":.6,"size":23,"margin":42},
            "backgrounds":[{"file":"bg.png","safe_zone":{"x":110,"y":800,"w":860,"h":300}}]}
        bg=0
    else:
        call("sendMessage",chat_id=chat,text="جرّب بكرة لو حابب تصميم جديد بالذكاء الاصطناعي، وده اختيار من المكتبة ليك 👇" if why in("user","global") else "ده اختيار من المكتبة مناسب لمعنى النص 👇")
        seen=SEEN.setdefault(uid,set()); st,bg=smart.pick(STYLES,t,seen); seen.add((st["id"],bg))
        if len(seen)>200: seen.clear()
    out=d+"/c.png"; R.make(st,bg,fid,t,out)
    ai=st["id"]=="gen"
    send_photo(chat,out,kb_card(pid,st["id"] if not ai else STYLES[0]["id"],fid,bg),cap(pid,st["id"],fid,bg,ai,smart.mood(t)) if ai else cap(pid,st["id"],fid,bg))
def handle(u):
    if "channel_post" in u or "edited_channel_post" in u:
        m=u.get("channel_post") or u["edited_channel_post"]; txt=m.get("text") or m.get("caption")
        if txt and "@"+m["chat"].get("username","")==CHANNEL:
            db.execute("insert or replace into posts values(?,?)",(m["message_id"],txt)); db.commit()
            if AUTO and "channel_post" in u:
                me=call("getMe")["username"]
                call("editMessageReplyMarkup",chat_id=m["chat"]["id"],message_id=m["message_id"],
                     reply_markup={"inline_keyboard":[[{"text":"شارك الاقتباس","url":f"https://t.me/{me}?start=p_{m['message_id']}"}]]})
    elif "message" in u:
        m=u["message"]; t=m.get("text","")
        if t.startswith("/start p_"):
            pid=int(t.split("p_")[1])
            if post_text(pid): call("sendMessage",chat_id=m["chat"]["id"],text="اختار الستايل:",reply_markup=kb_styles(pid))
            else: call("sendMessage",chat_id=m["chat"]["id"],text="مقدرتش ألاقي المنشور ده.")
        elif t.startswith("/start"): call("sendMessage",chat_id=m["chat"]["id"],text="أهلًا! اضغط «شارك الاقتباس» تحت أي منشور في القناة.")
    elif "callback_query" in u:
        q=u["callback_query"]; a=q["data"].split(":"); chat=q["message"]["chat"]["id"]; uid=q["from"]["id"]
        call("answerCallbackQuery",callback_query_id=q["id"])
        if a[0]=="p": call("sendMessage",chat_id=chat,text="اختار الستايل:",reply_markup=kb_styles(a[1]))
        elif a[0]=="s": call("sendMessage",chat_id=chat,text="اختار الخط:",reply_markup=kb_fonts(a[1],a[2]))
        elif a[0]=="f": card(chat,uid,a[1],a[2],a[3])
        elif a[0]=="n": new_design(chat,uid,a[1],a[2])
        elif a[0]=="g": card(chat,uid,a[1],a[2],a[3],int(a[4]))
def main():
    off=0
    while True:
        for u in call("getUpdates",offset=off,timeout=50,allowed_updates=["message","callback_query","channel_post","edited_channel_post"]):
            off=u["update_id"]+1
            try: handle(u)
            except Exception as e: print("err",type(e).__name__)
if __name__=="__main__": main()
