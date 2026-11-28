"""Manifest-driven renderer. Styles in styles/<id>/style.json, fonts in fonts.json."""
import json,os,glob,html,random,subprocess,tempfile,sys
BASE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,BASE)
FONTS=json.load(open(BASE+'/fonts.json'))
def load_styles():
    out=[]
    for p in glob.glob(BASE+'/styles/*/style.json'):
        st=json.load(open(p));d=os.path.dirname(p)
        st['_dir']=d;st['backgrounds']=[b for b in st['backgrounds'] if os.path.exists(d+'/'+b['file'])]
        if st['backgrounds']:out.append(st)
    return sorted(out,key=lambda s:s.get('order',99))
def to_html(text):
    lines=[l.strip() for l in text.strip().split('\n') if l.strip()]
    long=len(text)>150 or len(lines)>=3
    if len(lines)>=2 and not long:
        h=''.join(f'<div class=n>{html.escape(l)}</div>' for l in lines)
    elif len(lines)>=2:
        h=''.join(f'<div class={"s" if i%2==0 else "a"}>{html.escape(l)}</div>' for i,l in enumerate(lines)) if len(text)<=400 else '<br>'.join(html.escape(l) for l in lines)
    else:h=html.escape(lines[0] if lines else '')
    return h,('right' if long else 'center')
def make(style,bg_i,font_id,text,out,author=''):
    f=[x for x in FONTS if x['id']==font_id] or [FONTS[0]]
    f=f[0];b=style['backgrounds'][bg_i%len(style['backgrounds'])]
    h,al=to_html(text[:600])
    st=json.loads(json.dumps(style))
    st['font'].update(family=f['family'],weight=f['weight'],line_height=f['lh'],max_px=min(st['font']['max_px'],f['max']),align=al)
    st['font']['min_px']=min(st['font']['min_px'],24)
    if 'quad' in b:
        import render_warp;render_warp.render(style['_dir'],b['file'],h,author,out,st)
    else:
        import gen_style
        gen_style.T=open(BASE+'/template.html').read()
        gen_style.render(style['_dir'],st,b['file'],h,author,out)
    return out
def random_bg(style,exclude=None):
    n=len(style['backgrounds']);c=[i for i in range(n) if i!=exclude] or [0];return random.choice(c)
