#!/usr/bin/env python3
"""Приёмка статей плана: что готово, что с блоком, что писать дальше.

  python3 scripts/priemka_statey.py             # сводка по №201–300 и отметка «черновик» в реестре
  python3 scripts/priemka_statey.py --voprosy   # все «ПРОВЕРИТЬ» одним списком для мастеров
"""
import csv, datetime, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
KR = pathlib.Path.home() / '.claude/znaniya/krasnyy-spisok/proverka.py'
PLAN = list(csv.DictReader(open(ROOT / 'docs/plan-blog-2026-12.csv', encoding='utf-8')))


def fayl(r):
    return ROOT / 'drafts/blog' / r['дата'] / (r['адрес'].split('/')[-1] + '.md')


def main():
    gotovo = [r for r in PLAN if fayl(r).exists()]
    if '--voprosy' in sys.argv:
        for r in gotovo:
            q = re.findall(r'<!--\s*ПРОВЕРИТЬ:(.*?)-->', fayl(r).read_text(encoding='utf-8'), re.S)
            if q:
                print(f"\n№{r['№']} {r['заголовок']}")
                for x in q:
                    print('-', ' '.join(x.split()))
        return 0
    ok, bad = [], []
    for r in gotovo:
        f = str(fayl(r)); out = []
        for c in (['scripts/proverka_stati.py', f], ['scripts/proverka_sag.py', f], [str(KR), f, '--sayt', 'teyes']):
            p = subprocess.run([sys.executable, *c], cwd=ROOT, capture_output=True, text=True)
            if p.returncode:
                out += [x.strip() for x in p.stdout.splitlines() if '✗' in x] or [p.stdout.strip()[-300:] or p.stderr.strip()[-300:]]
        (bad if out else ok).append(r['№'])
        for x in out:
            print(f"№{r['№']} {x}")
    # реестр: принятые проверкой – «черновик»
    p = ROOT / 'docs/stati-reestr.csv'
    rows = list(csv.DictReader(open(p, encoding='utf-8')))
    for x in rows:
        if x['nomer'] in ok and x['ploshchadka'] == 'сайт' and x['status'] == 'план':
            x['status'], x['data_chernovik'] = 'черновик', datetime.date.today().isoformat()
    with open(p, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"прошли {len(ok)}: {' '.join(ok)}\nс блоком {len(bad)}: {' '.join(bad)}")
    print('дальше:', ' '.join(r['№'] for r in PLAN if r not in gotovo))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
