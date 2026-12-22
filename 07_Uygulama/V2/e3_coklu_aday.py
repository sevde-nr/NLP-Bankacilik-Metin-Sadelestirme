"""Targeted development experiment; no training or test-set access."""
import hashlib
import json
import time
from pathlib import Path

IDS = (1, 33, 44, 89, 182, 198, 199, 200, 205)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, obj):
    tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    tmp.replace(p)


def main():
    import e3_degerlendirme as e3
    import e2_degerlendirme as e
    import aday_secici_v2 as sec
    import anlamsal_kontrol as ak
    import torch
    u = e.adaptor_sec('e3')
    root = e3.CIKTI
    paths = list(root.glob('uretim_pilot_e3_*.jsonl'))
    if len(paths) != 1:
        raise RuntimeError('Expected exactly one E3 pilot generation file')
    raw = e.satirlar(paths[0])
    old = {int(r['id']): r for r in raw}
    val = {int(r['id']): r['orijinal'] for r in e.g.oku('val')}
    assert len(raw) == len(old) == 16 and set(IDS) <= old.keys() & val.keys()
    out = root / 'coklu_aday_v1'
    out.mkdir(exist_ok=True)
    p = out / 'checkpoint.json'
    base = Path(__file__).resolve().parent
    files = sorted(base.glob('*.py'))
    signature = {'raw': digest(paths[0]), 'adapter': e.SHA['e3'],
                 'sources': {str(i): hashlib.sha256(val[i].encode()).hexdigest() for i in IDS},
                 'code': {f.name: digest(f) for f in files},
                 'v1': digest(Path(u.v1.__file__)),
                 'settings': 'nf4/fp16; T=.7; p=.95; rep=1.05; bs=2; seed=42000+id*10+pair; NLI=true; default training prompt'}
    state = json.loads(p.read_text(encoding='utf-8')) if p.exists() else {'signature': signature, 'records': {}}
    if state['signature'] != signature:
        raise RuntimeError('Checkpoint provenance changed; preserve old directory and investigate.')
    records = state['records']
    motor = None
    for pos, i in enumerate(IDS, 1):
        r = records.setdefault(str(i), {'candidates': [old[i]], 'reports': {}, 'seconds': {}})
        assert r['candidates'][0] == old[i]
        while len(r['candidates']) < 5:
            if motor is None:
                motor = u.motor_yukle(quantization='nf4', hesap_tipi='fp16')
            pair = (len(r['candidates']) - 1) // 2
            print(f'[{pos}/9] ID {i}: generating pair {pair+1}/2', flush=True)
            t = time.perf_counter()
            a = u.UretimAyari(toplu_boyut=2, sicaklik=.7, top_p=.95, tekrar_cezasi=1.05, tohum=42000+i*10+pair)
            new = u.aday_uret(motor, val[i], 2, a)
            assert len(new) == 2
            r['candidates'].extend(new)
            r['seconds'][f'pair{pair}'] = round(time.perf_counter()-t, 3)
            save(p, state)
    if motor is not None:
        del motor
        u.motor_bosalt()
    print('Generation complete: 45 candidates. Validation begins.', flush=True)
    ak.modeli_yukle()
    ak._nli_hesapla.cache_clear()
    for pos, i in enumerate(IDS, 1):
        r = records[str(i)]
        cache = {}
        for j, candidate in enumerate(r['candidates'], 1):
            key = str(j)
            ham = candidate['ham']
            ck = (val[i], ham, True)
            if key not in r['reports']:
                print(f'[{pos}/9] ID {i}: validation {j}/5', flush=True)
                t = time.perf_counter()
                report = cache.get(ck)
                if report is None:
                    report = sec.aday_degerlendir(val[i], ham, nli_kullan=True)
                if 'teknik_hata' in report['kontroller']:
                    raise RuntimeError(str(report['kontroller']['teknik_hata']))
                r['reports'][key] = report
                r['seconds'][f'validation{j}'] = round(time.perf_counter()-t, 3)
                save(p, state)
            cache[ck] = r['reports'][key]
        result = sec.aday_sec(val[i], [c['ham'] for c in r['candidates']], nli_kullan=True, onbellek=cache)
        r['selection'] = result
        save(p, state)
        chosen = result['secilen'] or result['inceleme_taslagi'] or {}
        print(f'ID {i}: {result["karar"]}; candidate={chosen.get("aday_id")}', flush=True)
    save(out / 'sonuc.json', {'scope': 'targeted development only', 'records': records, 'signature': signature})
    print('COMPLETE: 9 records, 45 candidates. Result:', out / 'sonuc.json', flush=True)


if __name__ == '__main__':
    main()
