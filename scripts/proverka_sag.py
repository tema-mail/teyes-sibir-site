#!/usr/bin/env python3
"""Проверка статьи блога по стандарту docs/standart-stati.md (поиск + ответы нейросетей).

  python3 scripts/proverka_sag.py drafts/blog/2026-12-26            # все статьи дня
  python3 scripts/proverka_sag.py drafts/blog/2026-12-26/x.md       # одна статья
  python3 scripts/proverka_sag.py --vse                             # все черновики с номером от 201

Дополняет proverka_stati.py (форма и план): таблица, сценарии «Если», длина фраз, ссылки на живые адреса,
блок из 5 вопросов, фраза «кто мы», автор, похожесть на другие черновики, чужие марки.
Меряет форму. Правду и пользу не видит – статью читает человек.
"""
import csv, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = 'https://teyes-sibir.ru'
KTO = ('TEYES Sibir – установочный центр в Новосибирске на Сухарной, 35, корпус 13: мультимедиа Teyes, '
       'сигнализации StarLine и Pandora, автозвук, русификация.')
BAN = [
    (r'(сказан\w*|описан\w*|упомянут\w*|писали|говорили) выше|см\. (выше|ниже)|об этом ниже|ссылк\w+ ниже|речь ниже',
     'абзац ссылается на соседний («выше», «ниже») – кусок должен быть понятен отдельно'),
    (r'качественн|профессионал|высококлассн|индивидуальн\w+ подход|команд\w+ эксперт', 'похвала себе вместо действия'),
    (r'важно отметить|стоит отметить|следует отметить|таким образом|в заключени|подводя итог|не просто .{3,40}, а ',
     'оборот нейросети'),
]
MARKI = {'toyota': 'тойот', 'lexus': 'лексус', 'honda': 'хонд', 'nissan': 'ниссан', 'infiniti': 'инфинити',
         'mazda': 'мазд', 'subaru': 'субару', 'mitsubishi': 'митсубиси', 'suzuki': 'сузуки', 'daihatsu': 'дайхатсу',
         'hyundai': 'хендай', 'kia': 'киа', 'bmw': 'бмв', 'mercedes': 'мерседес', 'audi': 'ауди',
         'volkswagen': 'фольксваген', 'skoda': 'шкод', 'ford': 'форд', 'renault': 'рено', 'lada': 'лад',
         'chery': 'чери', 'haval': 'хавал', 'geely': 'джили', 'changan': 'чанган', 'tenet': 'тенет',
         'chevrolet': 'шевроле', 'opel': 'опель', 'peugeot': 'пежо', 'volvo': 'вольво', 'zeekr': 'зикр'}


def parse(path):
    t = path.read_text(encoding='utf-8')
    m = re.match(r'---\n(.*?)\n---\n(.*)', t, re.S)
    if not m:
        return None, t
    fm = {}
    for line in m.group(1).splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            fm[k.strip()] = v.strip()
    return fm, m.group(2)


def plain(body):
    return re.sub(r'<!--.*?-->', '', body, flags=re.S)


def shingles(text, n=8):
    text = text.replace(KTO, ' ')
    w = re.findall(r'[а-яёa-z0-9]+', re.sub(r'\]\([^)]*\)|https?://\S+', ' ', text.lower()))
    return {' '.join(w[i:i + n]) for i in range(len(w) - n + 1)}


def zhivye():
    f = ROOT / 'docs/zhivye-adresa.txt'
    ok = {x.strip().rstrip('/') for x in f.read_text().splitlines()} if f.exists() else set()
    for p in sorted((ROOT / 'docs').glob('plan-blog-*.csv')):
        for r in csv.DictReader(open(p, encoding='utf-8')):
            if r['площадка'] == 'сайт':
                ok.add(r['адрес'].rstrip('/'))
    return ok


def check(path, ok, drugie):
    b, w = [], []
    fm, body = parse(path)
    if fm is None:
        return ['нет шапки'], []
    tx = plain(body)
    if 'Артём Галимов' not in fm.get('avtor', ''):
        b.append('в шапке нет avtor: Артём Галимов, основатель техцентра')
    for rx, why in BAN:
        m = re.search(rx, tx, re.I)
        if m:
            b.append(f'{why}: «{tx[max(0, m.start() - 30):m.end() + 30].strip()}»')
    if not re.search(r'^\|.*\|\s*\n\|[\s:|-]+\|\s*$', tx, re.M):
        b.append('нет таблицы (правило 5)')
    esli = len(re.findall(r'(?:^|[.!?:;]\s+|\n\s*[-*]\s*(?:\*\*)?|\|\s*|\*\*)Если\b', tx))
    if esli < 3:
        b.append(f'сценариев «Если…» {esli}, нужно от 3 (правило 6)')
    proza = re.sub(r'^\|.*$|^#+ .*$|^\s*[-*] ', ' ', tx, flags=re.M)
    proza = re.sub(r'\]\([^)]*\)|https?://\S+|[\[\]*`]', ' ', proza)
    fr = [len(re.findall(r'\w+', s)) for s in re.split(r'(?<=[.!?])\s+', proza) if re.search(r'\w', s)]
    dl = sum(1 for n in fr if n > 25)
    if fr and dl / len(fr) > 0.08:
        b.append(f'длинных фраз (больше 25 слов) {dl} из {len(fr)} – {dl / len(fr):.0%}, можно до 8% (правило 4)')
    if not re.search(r'пришлите|прислать', tx, re.I):
        b.append('нет «что прислать до записи» (правило 11)')
    faq = re.search(r'^## Вопросы.*?$(.*?)(?=^## |\Z)', body, re.S | re.M)
    q = re.findall(r'^### (.+)$', faq.group(1), re.M) if faq else []
    if len(q) != 5:
        b.append(f'в «## Вопросы» {len(q)} вопросов, нужно ровно 5 (правило 12)')
    for x in q:
        if re.search(r'teyes sibir|тиайс сибирь', x, re.I):
            b.append(f'название компании в вопросе: «{x}» – вопрос голосом клиента')
    if faq and not re.search(r'^Нет[,. ]', faq.group(1), re.M):
        w.append('в блоке вопросов нет ответа, начинающегося с «Нет» (правило 7)')
    if tx.count(KTO) != 1:
        b.append(f'фраза «кто мы» должна стоять один раз слово в слово, сейчас {tx.count(KTO)} (правило 13)')
    after = body.split('\n', 2)[-1] if body.lstrip().startswith('#') else body
    first = [p for p in re.sub(r'^#.*$', '', body, flags=re.M).strip().split('\n\n') if p.strip()][0]
    if 'овосибирск' not in first:
        b.append('в первом абзаце нет Новосибирска (правило 1)')
    links = {u.split('#')[0].split('?')[0].rstrip('/') for u in re.findall(r'\]\((https://teyes-sibir\.ru[^)\s]*)\)', tx)}
    paths = {u[len(SITE):] or '/' for u in links}
    if len(paths) < 5:
        b.append(f'разных ссылок на сайт {len(paths)}, нужно от 5 (правило 14)')
    for p in sorted(paths):
        if p != '/' and p not in ok:
            b.append(f'адреса нет на сайте и в плане: {p}')
    foto = re.findall(r'!\[[^\]]*\]\((https://teyes-sibir\.ru[^)\s]*)\)', tx)
    # похожесть на другие черновики
    a = shingles(tx)
    for name, sh in drugie.items():
        if name == path.name or not a:
            continue
        share = len(a & sh) / len(a)
        if share > 0.15:
            b.append(f'повторяет {name} на {share:.0%} – это подстановка названия, переписать своими фактами (правило 8)')
        elif share > 0.08:
            w.append(f'похожа на {name} на {share:.0%}')
    # чужие марки
    h1 = (re.findall(r'^# (.+)$', body, re.M) or [''])[0].lower() + ' ' + fm.get('zapros', '').lower()
    svoi = {k for k, v in MARKI.items() if re.search(rf'\b{k}\b', h1) or re.search(rf'\b{v}', h1)}
    if svoi:
        low = tx.lower()
        chuzhie = sorted(k for k, v in MARKI.items() if k not in svoi and (re.search(rf'\b{k}\b', low) or re.search(rf'\b{v}[а-яё]{{0,3}}\b', low)))
        if chuzhie:
            w.append('в статье про марку названы другие марки: ' + ', '.join(chuzhie) + ' – проверить, не утечка ли')
    return b, w


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    vse = [f for f in sorted((ROOT / 'drafts/blog').glob('*/*.md'))]
    nov = []
    for f in vse:
        fm, body = parse(f)
        if fm and fm.get('ploshchadka') == 'сайт':
            nov.append((f, int(fm.get('nomer', 0) or 0), body))
    if sys.argv[1] == '--vse':
        files = [f for f, n, _ in nov if n >= 201]
    else:
        p = pathlib.Path(sys.argv[1]).resolve()
        files = sorted(p.glob('*.md')) if p.is_dir() else [p] if p.is_file() else []
        files = [f for f in files if not f.name.endswith('.dzen.md')]
    if not files:
        print('нечего проверять')
        return 2
    ok = zhivye()
    drugie = {f.name: shingles(plain(body)) for f, n, body in nov}
    bad = 0
    for f in files:
        b, w = check(f, ok, drugie)
        print(('БЛОК ' if b else 'ок   ') + str(f.relative_to(ROOT)))
        for x in b:
            print('   ✗', x)
        for x in w:
            print('   ·', x)
        bad += bool(b)
    print(f'итого {len(files)}, с блоком {bad}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
