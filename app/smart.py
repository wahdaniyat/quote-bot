"""Free, no-API mood detection + smart background pick. Mood from keyword roots (Arabic, diacritics stripped)."""
import re,random
MOODS={
 'sad':['حزن','دمع','بكاء','فراق','وداع','غياب','وحد','ألم','جرح','ليل','رحيل','فقد','موت','حنين'],
 'patience':['صبر','انتظار','سفن','رياح','دهر','أيام','زمن','تجلد','احتمل','هدوء','سكون'],
 'hope':['أمل','فجر','صباح','نور','شمس','بداية','ضوء','تفاؤل','غد','فرج','أحلام','حلم'],
 'love':['حب','عشق','هوى','قلب','وصل','شوق','غرام','عيون','ورد'],
 'pride':['عز','مجد','كرامة','فخر','سيف','خيل','بطول','شجاع','همة','عزيمة','قوة','طموح'],
 'wisdom':['حكمة','علم','عقل','كتاب','قلم','معرفة','تجربة','درس','فكر','سر','حياة'],
 'faith':['الله','رب','دعاء','إيمان','توكل','رحمة','سجود','يقين','جنة','قدر'],
}
# mood -> style ids ordered by fit
FIT={'sad':['art_cine','art_ink','red_night','art_water','art_surreal'],
 'patience':['art_oil','art_water','art_minimal','art_cine','art_surreal'],
 'hope':['dawn_rider','art_water','art_oil','art_retro','art_surreal'],
 'love':['ornate_paper','art_gilded','red_night','art_water','art_retro'],
 'pride':['threshold','art_oil','dawn_rider','red_night','art_cine'],
 'wisdom':['paper','art_ink','ornate_paper','art_gilded','art_minimal'],
 'faith':['art_geo','art_gilded','ornate_paper','art_minimal','threshold']}
def norm(t): return re.sub('[\u064b-\u0652\u0640]','',t)
def mood(text):
    t=norm(text);sc={m:sum(t.count(w) for w in ws) for m,ws in MOODS.items()}
    m=max(sc,key=sc.get);return m if sc[m]>0 else 'wisdom'
def pick(styles,text,seen=()):
    """styles: loaded style dicts. seen: set of (style_id,bg_i) already shown to this user. Returns (style,bg_i)."""
    ids={s['id']:s for s in styles};m=mood(text)
    cands=[(s,i) for sid in FIT[m] if sid in ids for s in [ids[sid]] for i in range(len(s['backgrounds'])) if (sid,i) not in seen]
    if not cands: cands=[(s,i) for s in styles for i in range(len(s['backgrounds']))]
    top=cands[:max(4,len(cands)//3)]  # favour best-fitting styles, random inside
    return random.choice(top)
