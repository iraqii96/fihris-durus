import json,re,collections,os,sys,hashlib,docx
AR=str.maketrans('٠١٢٣٤٥٦٧٨٩','0123456789')
TOPICS=[ # (pattern, name, section)
 (r'فروع العلم الإجمالي','فروع العلم الإجمالي','الفقه'),
 (r'تعارض الأدلة','تعارض الأدلة','الأصول'),
 (r'مبحث الأوامر|مسألة الضد|خلاصة الأصول','مبحث الأوامر','الأصول'),
 (r'مبحث النواهي','مبحث النواهي','الأصول'),
 (r'كتاب الإجارة','كتاب الإجارة','الفقه'),
 (r'المسائل المستحدثة','فقه المسائل المستحدثة','الفقه'),
 (r'قضاء الصوم','قضاء الصوم وفروعه','الفقه'),
 (r'قاعدة لا ضرر','تطبيقات قاعدة لا ضرر','الفقه'),
 (r'درس التفسير','دروس التفسير','التفسير'),
 (r'بحث العقائد','بحث العقائد','العقائد'),
 (r'الموعظة الأسبوعية','الموعظة الأسبوعية','المواعظ'),
]
DAYS='السبت|الأحد|الاحد|الاثنين|الإثنين|الثلاثاء|الأربعاء|الاربعاء|الخميس|الجمعة|اليوم'
DATE=re.compile(r'[-–]?\s*(?:يوم\s*|ليلة\s*)?(?:'+DAYS+r')\s*\d.*$')
def clean(s): return re.sub(r'[\u200e\u200f\u2068\u2069\u202a-\u202e]','',s)
def label(x):
    c=clean(x['caption'].split('\n')[0]).strip()
    if not c: c=re.sub(r'^\d+_','',x['file']).rsplit('.',1)[0].replace('_',' ')
    c=re.sub(r'\.(pdf|docx)$','',c).replace('#التفسير','').strip()
    return c.translate(AR)
def parse(x):
    c=label(x)
    m0=re.match(r'^(\d+)\.\s*بحث العق',c)
    if m0: return dict(topic='بحث العقائد',section='العقائد',n=int(m0.group(1)),t='',d='',raw=c)
    if 'العقائد (الدرس الأول' in c: return dict(topic='بحث العقائد',section='العقائد',n=1,t='الدروس 1–20 (مجموعة)',d='',raw=c)
    if c.startswith('خلاصة') or 'خارطة البحوث في اقتضاء' in c or c.startswith('تتمة البحث السابق'):
        mm=re.search(r'(?:مبحث|بحث)\s*(\d+)',c)
        t=c if not c.startswith('خلاصة') else 'خلاصة'+(' – مسألة الضد' if 'الضد' in c else '')
        if c.startswith('تتمة'): t=c
        dm=re.search(r'(\d+\s*(?:ربيع|جماد)\S*\s*\S*\s*14\d\d)',c)
        return dict(topic='مبحث الأوامر',section='الأصول',n=int(mm.group(1)) if mm else None,t=t,d=dm.group(1) if dm else '',raw=c)
    if c.startswith('فروع العلم الإجمالي من العروة'): return dict(topic='فروع العلم الإجمالي',section='الفقه',n=0,t='متن الفروع من العروة الوثقى',d='',raw=c)
    for pat,name,sec in TOPICS:
        m=re.search(pat,c)
        if m: break
    else:
        g=re.match(r'^(?:تقرير\s*)?(?:بحث\s*(الفقه|الأصول)\s*[-–]\s*)?([^\d()]{3,40}?)\s*\(?(\d+)',c)
        if g and x.get('caption','').strip() and re.match(r'^(?:تقرير\s*)?(?:بحث|درس|مبحث|جلسة|كتاب)',c) and 'منير' not in c:
            name=g.group(2).strip(' -–:');sec=g.group(1) or 'دروس أخرى'
            TOPICS.append((re.escape(name),name,sec));return parse(x)
        return dict(topic='متفرقات',section='متفرقات',n=None,t=c,d='',raw=c)
    rest=c[m.end():] if name not in('مبحث الأوامر',) or 'مبحث الأوامر' in c else c
    if name=='مبحث الأوامر' and 'مبحث الأوامر' not in c:
        rest=re.sub(r'^خلاصة (مبحث|بحث|الأصول)','',c)
    mm=re.match(r'\s*(?:وفروعه)?\s*\(?\s*(\d+)(?:\s*[-–]\s*(\d+))?\s*\)?',rest)
    n=int(mm.group(1)) if mm else None
    n2=int(mm.group(2)) if mm and mm.group(2) else None
    tail=rest[mm.end():] if mm else rest
    dm=re.search(r'(?:يوم|ليلة)?\s*(?:'+DAYS+r')\s*\d+\s*\S+.*?14\d\d\s*(?:هج|هـ|ه)?\.?',tail)
    d=dm.group(0).strip() if dm else ''
    t=tail[:dm.start()]+tail[dm.end():] if dm else tail
    t=re.sub(r'^[\s\-–:]+|[\s\-–:.]+$','',t)
    t=re.sub(r'\s+',' ',t)
    if 'خلاصة' in c: t=('خلاصة'+(' – '+t if t else ''))
    if n2: t=f'الدروس {n}–{n2}'+(' – '+t if t else '')
    return dict(topic=name,section=sec,n=n,t=t,d=d,raw=c)

def parse_all(R):
    P=[]
    for x in R:
        p=parse(x)
        if not p['t'] and p['topic']!='متفرقات':
            y=dict(x);y['caption']=''
            q=parse(y)
            if q['topic']==p['topic'] and q['t'] and not re.fullmatch(r'[\d\s()–-]+',q['t']):
                t=re.split(r'\s(?:يوم\s|ليلة\s?)?(?:السبت|الأحد|الاحد|الاثنين|الإثنين|الثلاثاء|الأربعاء|الاربعاء|الخميس|الجمعة)(?:\s|$)',' '+q['t'])[0].strip(' -–')
                t=re.sub(r'\s+%s$'%p['n'],'',t) if p['n'] is not None else t
                if not t.startswith('ليلة'): p['t']=t
        p['id']='%06d'%x['id'];p['type']=x['type'];p['date']=x['date'];P.append(p)
    return P
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R=json.load(open(os.path.join(ROOT,'tools/messages.json')))
for x in R: x['file']=x.get('file') or ''
def key(c):
    c=c.split('\n')[0]; c=re.sub(r'\.(pdf|docx)$','',c.strip()); return re.sub(r'[\s\u200e\u2068\u2069]+',' ',c).strip()
W={key(x['caption']) for x in R if x['type']=='word' and x['caption'].strip()}
paired={'%06d'%x['id'] for x in R if x['type']=='pdf' and x['caption'].strip() and key(x['caption']) in W}
P=parse_all(R)
# تصحيح أخطاء الترقيم في القناة (رقم المنشور: الرقم الصحيح، أو None للحذف)
FIX={'002270':None,   # نسخة أولى من الإجارة 105 نُشرت برقم 104، والنسخة الكاملة منشورة بعدها
     '004686':396,    # الإجارة: نُشر برقم 395 مكرراً، والصحيح 396
     '000788':11,     # الأوامر: نُشر برقم 10 مكرراً، والصحيح 11
     '002991':270}    # الأوامر: نُشر برقم 260 مكرراً، والصحيح 270
P=[p for p in P if not (p['id'] in FIX and FIX[p['id']] is None)]
for p in P:
    if p['id'] in FIX: p['n']=FIX[p['id']]
L=[p for p in P if not(p['type']=='pdf' and p['id'] in paired) and p['id']!='000012']
HEAD=('بسم الله','والصلاة والسلام','واللعن','اعوذ','أعوذ','وصل الله','وصلى الله','والحمد لله رب','الحمد لله رب')
BID=re.compile(r'[\u200e\u200f\u2068\u2069\u202a-\u202e\ufeff]')
def strip_head(lines,topic):
    out=[];i=0
    while i<len(lines) and i<8:
        l=lines[i]
        if l.startswith(HEAD) or (i<2 and l.startswith('خلاصة') and len(l)<150) or ('منير الخباز' in l and len(l)<200) or (re.match(r'^(تقرير\s*)?(بحث|درس|مبحث|جلسة)',l) and len(l)<160 and re.search(r'14\d\d|[-–]',l) and i<2):
            i+=1;continue
        break
    return lines[i:]
def word_text(p):
    fn=os.path.join(ROOT,'f',p['id']+'.docx')
    if not os.path.exists(fn): return None
    s='\n'.join(q.text for q in docx.Document(fn).paragraphs)
    lines=[BID.sub('',l).strip() for l in s.split('\n')]
    lines=[re.sub(r'\s+',' ',l) for l in lines if l.strip()]
    return strip_head(lines,p['topic'])
def ocr_text(p):
    f=os.path.join(ROOT,'tools/ocr',p['id']+'.txt')
    if not os.path.exists(f): return None
    pages=open(f).read().split('\f')
    paras=[];hdr=None
    for pg in pages:
        blocks=re.split(r'\n\s*\n',pg)
        bl=[]
        for b in blocks:
            ls=[BID.sub('',l).strip() for l in b.split('\n') if l.strip()]
            ls=[l for l in ls if not re.fullmatch(r'[\d٠-٩\s.\-–]+',l)]
            if ls: bl.append(ls)
        if bl:
            first=bl[0][0]
            if hdr is None and re.match(r'^(تقرير\s*)?(بحث|درس|مبحث|جلسة|الموعظة)',first) and len(first)<200: hdr=first
            if hdr and (first==hdr or (len(first)<200 and first[:25]==hdr[:25])):
                bl[0]=bl[0][1:]
        for ls in bl:
            cur=''
            for l in ls:
                if cur and re.match(r'^([\d٠-٩]+\s*[-–.)]|[أابتثجحد]\s*[-–)]|الأول|الثاني|الثالث|الجهة|الصورة|المقام|الأمر)',l):
                    paras.append(cur);cur=l
                else: cur=(cur+' '+l).strip()
            if cur: paras.append(cur)
    paras=[re.sub(r'\s*»',' ،',x).replace(' ،','،').strip() for x in paras]
    paras=[re.sub(r'([^\sاويىئؤآأإء])ء(?=\s|$)',r'\1،',x).replace('،ء','،') for x in paras]
    paras=[re.sub(r'\s+',' ',x) for x in paras if x]
    return strip_head(paras,p['topic'])
topics=collections.OrderedDict()
ORDER=['كتاب الإجارة','فروع العلم الإجمالي','قضاء الصوم وفروعه','تطبيقات قاعدة لا ضرر','فقه المسائل المستحدثة','مبحث الأوامر','مبحث النواهي','تعارض الأدلة','دروس التفسير','بحث العقائد','الموعظة الأسبوعية','متفرقات']
SLUG={'كتاب الإجارة':'ijara','فروع العلم الإجمالي':'furu','قضاء الصوم وفروعه':'sawm','تطبيقات قاعدة لا ضرر':'ladarar','فقه المسائل المستحدثة':'mustahdatha','مبحث الأوامر':'awamir','مبحث النواهي':'nawahi','تعارض الأدلة':'taarud','دروس التفسير':'tafsir','بحث العقائد':'aqaid','الموعظة الأسبوعية':'mawiza','متفرقات':'mutafarriqat'}
# توحيد صيغة الاسم في عناوين الدروس (نصوص الدروس نفسها لا تُمسّ)
NAME=re.compile(r'(?:سماحة\s+)?(?:آية الله\s+)?(?:العلامة\s+)?(?:الأستاذ\s+السيد|السيد\s+ال[أا]ستاذ|السيد)\s+منير\s+الخباز')
for p in L:
    p['t']=NAME.sub('الأستاذ السيد منير الخباز',p['t'])
    p['kh']='خلاصة' in p['t']
    m=re.match(r'^(ليلة\s*\d+\s*(?:شهر\s*)?رمضان\s*\d*\s*هـ?)$',p['t'])
    if m: p['d']=p['t'];p['t']=''
g=collections.defaultdict(list)
for p in L: g[(p['topic'],p['n'],p['kh'])].append(p)
drop=set();nocr=0
for k,v in g.items():
    if k[1] is None: continue
    ws=[x for x in v if x['type']=='word'];ps=[x for x in v if x['type']=='pdf']
    if ws and ps:
        for x in ps:
            drop.add(x['id'])
            if x['t']:
                cand=[w for w in ws if not w['t']]
                if cand: min(cand,key=lambda w:abs(int(w['id'])-int(x['id'])))['t']=x['t']
L=[p for p in L if p['id'] not in drop]
for p in L:
    if p['topic'] not in ORDER: ORDER.insert(len(ORDER)-1,p['topic']);SLUG[p['topic']]='x'+hashlib.md5(p['topic'].encode()).hexdigest()[:6]
out={t:[] for t in ORDER}
for p in sorted(L,key=lambda p:int(p['id'])):
    paras=word_text(p) if p['type']=='word' else ocr_text(p)
    if paras is None: nocr+=1;continue
    rec=dict(n=p['n'],t=p['t'],d=p['d'],m=int(p['id']),o=1 if p['type']=='pdf' else 0,p=paras)
    r2=re.match(r'^الدروس (\d+)–(\d+)',p['t'])
    if r2: rec['n2']=int(r2.group(2))
    if 'خلاصة' in p['t']: rec['k']=1
    out[p['topic']].append(rec)
# sort within topic: by n; None -> after previous message's n
T=[]
for name in ORDER:
    ls=out[name];prev=-1
    for x in ls:
        x['kh']=x.pop('k',0)
        if x['n'] is None: x['k']=prev+0.5
        else: x['k']=x['n'];prev=x['n']
    ls.sort(key=lambda x:(x['k'],1 if 'خلاصة' in x['t'] else 0,x['m']))
    if name=='متفرقات':
        for i,x in enumerate(ls): x['n']=None
    for i,x in enumerate(ls):
        x['i']=i+1; del x['k']
        if not x['kh']: del x['kh']
    sec={p['topic']:p['section'] for p in P}.get(name,'متفرقات')
    if ls: T.append(dict(name=name,slug=SLUG[name],section=sec,lessons=ls))
os.makedirs(os.path.join(ROOT,'t'),exist_ok=True)
idx=[]
for t in T:
    json.dump([l['p'] for l in t['lessons']],open(os.path.join(ROOT,'t',t['slug']+'.json'),'w'),ensure_ascii=False,separators=(',',':'))
    idx.append(dict(name=t['name'],slug=t['slug'],section=t['section'],lessons=[{k:v for k,v in l.items() if k!='p'}|{'c':len(l['p'])} for l in t['lessons']]))
json.dump({'topics':idx},open(os.path.join(ROOT,'index.json'),'w'),ensure_ascii=False,separators=(',',':'))
print('missing ocr',nocr,'dropped',len(drop))
for t in T: print(t['name'],len(t['lessons']),sum(len(l['p']) for l in t['lessons']))

