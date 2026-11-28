"""Render entrypoint: Telegram webhook server for the quote-card bot.
Secrets come from Render Environment variables only: BOT_TOKEN, WEBHOOK_SECRET, optional CF_ACCOUNT_ID + CF_API_TOKEN.
Nothing is posted to the channel; AUTO_BUTTON is forced off here."""
import os,sys,json,re,html,threading,queue,time,urllib.request
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
os.chdir(os.path.dirname(os.path.abspath(__file__)))
S='/tmp/secrets';os.makedirs(S,exist_ok=True);os.chmod(S,0o700)
def w(name,val):
    p=f'{S}/{name}';open(p,'w').write(val.strip());os.chmod(p,0o600);return p
BOT=os.environ.get('BOT_TOKEN','').strip();SECRET=os.environ.get('WEBHOOK_SECRET','').strip()
if not BOT or not SECRET: sys.exit('Missing BOT_TOKEN or WEBHOOK_SECRET in Environment')
os.environ['BOT_TOKEN_FILE']=w('bot',BOT);os.environ['AUTO_BUTTON']='0'
if os.environ.get('CF_API_TOKEN'):os.environ['CF_API_TOKEN_FILE']=w('cf',os.environ['CF_API_TOKEN'])
import bot
CH=os.environ.get('CHANNEL','@wahdaniyat').lstrip('@');CACHE={}
def fetch_post(pid):
    pid=int(pid)
    if pid in CACHE:return CACHE[pid]
    try:
        r=urllib.request.urlopen(urllib.request.Request(f'https://t.me/{CH}/{pid}?embed=1&mode=tme',headers={'User-Agent':'Mozilla/5.0'}),timeout=20).read().decode()
        m=re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>',r,re.S)
        if not m:return None
        t=re.sub(r'<br\s*/?>','\n',m.group(1));t=html.unescape(re.sub(r'<[^>]+>','',t)).replace('\u200f','').strip()
        if t:CACHE[pid]=t;
        if len(CACHE)>500:CACHE.clear()
        return t or None
    except Exception:return None
bot.post_text=fetch_post
Q=queue.Queue();SEEN=set();LOCK=threading.Lock()
def worker():
    while True:
        u=Q.get()
        try:
            with LOCK:bot.handle(u)
        except Exception as e:print('err',type(e).__name__,flush=True)
threading.Thread(target=worker,daemon=True).start()
class H(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        self.send_response(200);self.end_headers();self.wfile.write(b'ok')
    def do_POST(self):
        n=int(self.headers.get('Content-Length','0'));body=self.rfile.read(n)
        if self.path!='/hook' or self.headers.get('X-Telegram-Bot-Api-Secret-Token')!=SECRET:
            self.send_response(403);self.end_headers();return
        self.send_response(200);self.end_headers()
        try:
            u=json.loads(body)
            if u['update_id'] in SEEN:return
            SEEN.add(u['update_id'])
            if len(SEEN)>2000:SEEN.clear()
            Q.put(u)
        except Exception:pass
def set_hook():
    url=os.environ.get('RENDER_EXTERNAL_URL') or os.environ.get('PUBLIC_URL')
    if not url:print('no RENDER_EXTERNAL_URL; webhook not set',flush=True);return
    bot.call('setWebhook',url=url.rstrip('/')+'/hook',secret_token=SECRET,allowed_updates=['message','callback_query','channel_post','edited_channel_post'],max_connections=3,drop_pending_updates=False)
    print('webhook set',flush=True)
if __name__=='__main__':
    set_hook()
    ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','10000'))),H).serve_forever()
