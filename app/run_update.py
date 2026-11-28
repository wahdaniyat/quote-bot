"""GitHub Actions entry: handle ONE Telegram update (card render). Secrets come from env (Actions secrets)."""
import os,sys,json,re,html,urllib.request
os.chdir(os.path.dirname(os.path.abspath(__file__)))
S='/tmp/secrets';os.makedirs(S,exist_ok=True)
def w(n,v):
    p=f'{S}/{n}';open(p,'w').write(v.strip());os.chmod(p,0o600);return p
os.environ['BOT_TOKEN_FILE']=w('bot',os.environ['BOT_TOKEN']);os.environ['AUTO_BUTTON']='0'
if os.environ.get('CF_API_TOKEN'):os.environ['CF_API_TOKEN_FILE']=w('cf',os.environ['CF_API_TOKEN'])
import bot
CH=os.environ.get('CHANNEL','@wahdaniyat').lstrip('@')
def fetch_post(pid):
    try:
        r=urllib.request.urlopen(urllib.request.Request(f'https://t.me/{CH}/{int(pid)}?embed=1&mode=tme',headers={'User-Agent':'Mozilla/5.0'}),timeout=20).read().decode()
        m=re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>',r,re.S)
        if not m:return None
        t=re.sub(r'<br\s*/?>','\n',m.group(1));t=html.unescape(re.sub(r'<[^>]+>','',t)).replace('\u200f','').strip()
        return t or None
    except Exception:return None
bot.post_text=fetch_post
_oc=bot.call
def _call(m,**p):
    if m=='answerCallbackQuery':
        try:return _oc(m,**p)
        except Exception:return None
    return _oc(m,**p)
bot.call=_call
bot.LAST.clear()
_ev=os.environ.get('GITHUB_EVENT_PATH')
u=json.loads(json.load(open(_ev))['client_payload']['update']) if _ev and 'UPDATE' not in os.environ else json.loads(os.environ['UPDATE'])
try:bot.handle(u)
except Exception as e:
    import traceback;traceback.print_exc()
    print('err',type(e).__name__,getattr(e,'read',lambda:b'')()[:300],flush=True)
    q=u.get('callback_query')
    if q:
        try:bot.call('sendMessage',chat_id=q['message']['chat']['id'],text='حصلت مشكلة في التصميم، جرّب تاني.')
        except Exception:pass
    sys.exit(1)
