import json,html,sys
from playwright.sync_api import sync_playwright
import os
S=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'');idx=json.load(open(S+'index.json'))
FD=os.path.join(S,'tools/fonts/')
DISC='تنبيه: هذه النصوص تفريغٌ لدروس السيد الأستاذ منير الخباز (دامت بركاته)، أُعدّت بجهدٍ شخصيٍّ مستقل لتيسير البحث والمراجعة، وليست صادرةً عن السيد الأستاذ (دامت بركاته) ولا عن أيّ جهةٍ رسمية. وهي عرضةٌ للخطأ والسهو في التفريغ والتصحيح، فالمرجع هو التسجيل الصوتي الأصلي، ولا يُنسب إلى السيد الأستاذ إلا ما ثبت بصوته.'
def head(l): return ('' if l['n'] is None else 'الدرس %d'%l['n'])+((('' if l['n'] is None else ' — ')+l['t']) if l['t'] else '')
e=html.escape
CSS=f'''@font-face{{font-family:A;src:url(file://{FD}amiri-arabic-400-normal.woff2)}}@font-face{{font-family:A;font-weight:700;src:url(file://{FD}amiri-arabic-700-normal.woff2)}}
@page{{size:A4;margin:22mm 20mm 20mm}}body{{font:15pt/1.9 A,serif;color:#16211f;direction:rtl;margin:0}}
.cv{{height:250mm;display:flex;flex-direction:column;justify-content:center;text-align:center;page-break-after:always}}
.cv .s{{color:#1f6f73;font-size:14pt}}.cv h1{{font-size:38pt;margin:10mm 0 4mm}}.cv .m{{color:#5d6b69}}.cv .d{{text-align:justify;font-size:11.5pt;color:#5d6b69;margin-top:30mm;border-top:1px solid #dbe5e4;padding-top:5mm}}
h2{{font-size:20pt;color:#1f6f73;margin:0;page-break-before:always}}.dt{{color:#5d6b69;font-size:11pt;margin:0 0 5mm}}.oc{{color:#9a6a2a;font-size:10.5pt;margin:0 0 4mm}}
p{{margin:0 0 2.5mm;text-align:justify}}'''
with sync_playwright() as pw:
    b=pw.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}))
    for t in idx['topics']:
        if len(sys.argv)>1 and t['slug'] not in sys.argv[1:]: continue
        P=json.load(open(S+'t/'+t['slug']+'.json'))
        h=[f'<div class="cv"><div class="s">فهرس دروس السيد الأستاذ منير الخباز (دامت بركاته)</div><h1>{e(t["name"])}</h1><div class="m">{e(t["section"])} · {len(t["lessons"])} درساً</div><div class="d">{e(DISC)}'+('<br>بعض دروس هذا الموضوع منشورة في القناة بصيغة PDF فقط، فاستُخرج نصها آلياً، وقد تقع فيها أخطاء في بعض الحروف والأرقام، وهي مؤشّرة تحت عناوينها.' if any(l['o'] for l in t['lessons']) else '')+'</div></div>']
        for l,ps in zip(t['lessons'],P):
            h.append(f'<h2>{e(head(l) or t["name"])}</h2>'+(f'<div class="dt">{e(l["d"])}</div>' if l['d'] else '')+('<div class="oc">[نص مستخرج آلياً من ملف PDF — قد تقع فيه أخطاء]</div>' if l['o'] else '')+''.join(f'<p>{e(x)}</p>' for x in ps))
        open('/tmp/p.html','w').write(f'<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><style>{CSS}</style><body>'+''.join(h)+'</body></html>')
        pg=b.new_page();pg.goto('file:///tmp/p.html');pg.wait_for_timeout(500)
        hdr=f'<div style="font:8pt sans-serif;color:#7a8785;width:100%;text-align:center;direction:rtl">{e(t["name"])} — دروس السيد الأستاذ منير الخباز (دامت بركاته)</div>'
        ftr='<div style="font:9pt sans-serif;color:#7a8785;width:100%;text-align:center"><span class="pageNumber"></span></div>'
        pg.pdf(path=S+'dl/'+t['slug']+'.pdf',format='A4',display_header_footer=True,header_template=hdr,footer_template=ftr,margin={'top':'22mm','bottom':'20mm','left':'20mm','right':'20mm'},print_background=True)
        pg.close();print(t['slug'],flush=True)
