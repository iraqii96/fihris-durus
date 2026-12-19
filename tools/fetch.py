"""يجلب المنشورات الجديدة من قناة الدروس ويحفظ ملفاتها في المستودع.

يحتاج ثلاثة متغيرات (أسرار GitHub): TG_API_ID و TG_API_HASH و TG_SESSION.
يكتب السطر CHANGED=1 في ملف GITHUB_OUTPUT إذا أُضيف شيء.
"""
import asyncio, json, os, re, subprocess, tempfile, glob, datetime
from telethon import TelegramClient
from telethon.sessions import StringSession

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHANNEL = 'DroosAlmoneer'
MSG = os.path.join(ROOT, 'tools/messages.json')
STATE = os.path.join(ROOT, 'tools/state.json')
OCR = os.path.join(ROOT, 'tools/ocr')
F = os.path.join(ROOT, 'f')
PDF_WAIT_HOURS = 36  # ننتظر نسخة الوورد قبل أن نعتمد ملف PDF وحده


def key(c):
    c = c.split('\n')[0]
    c = re.sub(r'\.(pdf|docx)$', '', c.strip())
    return re.sub(r'[\s\u200e\u2068\u2069]+', ' ', c).strip()


def ocr_pdf(src, dst):
    d = tempfile.mkdtemp()
    subprocess.run(['pdftoppm', '-r', '300', '-gray', '-png', src, f'{d}/p'], check=True)
    pages = []
    for f in sorted(glob.glob(f'{d}/p*.png')):
        pages.append(subprocess.run(['tesseract', f, '-', '-l', 'ara', '--psm', '3'],
                                    capture_output=True, text=True).stdout)
    open(dst, 'w').write('\n\f\n'.join(pages))


async def main():
    M = json.load(open(MSG))
    state = json.load(open(STATE))
    known = {m['id'] for m in M}
    last = max(known)
    changed = False
    raw = os.environ['TG_SESSION']
    sess = ''.join(re.findall(r'[A-Za-z0-9+/=_-]', raw))
    if not sess.startswith('1') or len(sess) < 300:
        raise SystemExit(f'قيمة TG_SESSION ناقصة أو منسوخة غلط (طولها {len(sess)} حرف، والمفروض حوالي 350 وتبدي بالرقم 1). انسخها كاملة من ملف أسرار_GitHub.txt')
    client = TelegramClient(StringSession(sess),
                            int(re.sub(r'\D', '', os.environ['TG_API_ID'])), os.environ['TG_API_HASH'].strip())
    await client.connect()
    if not await client.is_user_authorized():
        raise SystemExit('جلسة تلغرام غير صالحة: أنشئ TG_SESSION من جديد')
    new = 0
    async for msg in client.iter_messages(CHANNEL, min_id=last, reverse=True):
        if not msg.document or msg.id in known:
            continue
        name = (msg.file.name or '') if msg.file else ''
        ext = os.path.splitext(name)[1].lower() or (msg.file.ext or '').lower()
        typ = {'.docx': 'word', '.pdf': 'pdf'}.get(ext)
        if not typ:
            continue
        date = (msg.date + datetime.timedelta(hours=3)).strftime('%Y-%m-%d %H:%M')
        rec = {'id': msg.id, 'date': date, 'type': typ,
               'file': f'{msg.id:06d}_' + re.sub(r'\s+', '_', name),
               'caption': msg.message or ''}
        if typ == 'word':
            await client.download_media(msg, file=os.path.join(F, f'{msg.id:06d}.docx'))
            changed = True
        M.append(rec)
        known.add(msg.id)
        new += 1
        print('جديد:', msg.id, typ, (rec['caption'] or name)[:80])

    # ملفات PDF التي لم تأتِ معها نسخة وورد بعد مدة الانتظار: نستخرج نصها آلياً
    words = {key(m['caption']) for m in M if m['type'] == 'word' and m['caption'].strip()}
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=3)
    for m in M:
        if m['type'] != 'pdf' or m['id'] <= state['baseline']:
            continue
        if m['caption'].strip() and key(m['caption']) in words:
            continue
        mid = f"{m['id']:06d}"
        if os.path.exists(os.path.join(OCR, mid + '.txt')):
            continue
        age = now - datetime.datetime.strptime(m['date'], '%Y-%m-%d %H:%M')
        if age.total_seconds() < PDF_WAIT_HOURS * 3600:
            continue
        msg = await client.get_messages(CHANNEL, ids=m['id'])
        if not msg or not msg.document:
            continue
        dst = os.path.join(F, mid + '.pdf')
        await client.download_media(msg, file=dst)
        ocr_pdf(dst, os.path.join(OCR, mid + '.txt'))
        print('استخراج آلي:', m['id'])
        changed = True

    await client.disconnect()
    if new:
        M.sort(key=lambda m: m['id'])
        json.dump(M, open(MSG, 'w'), ensure_ascii=False, indent=0)
        changed = True
    print('منشورات جديدة:', new)
    out = os.environ.get('GITHUB_OUTPUT')
    if out:
        open(out, 'a').write(f'changed={1 if changed else 0}\n')


asyncio.run(main())
