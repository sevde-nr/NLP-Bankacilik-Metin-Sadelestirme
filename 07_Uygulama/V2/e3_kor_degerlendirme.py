import argparse
import inspect
import e3_degerlendirme as e3
import e2_degerlendirme as e

e.CIKTI = e3.CIKTI
e.OKUMA = e.CIKTI / 'e3_kor_okuma.md'
e.KARARLAR = e.CIKTI / 'e3_kor_kararlar.json'
e.ANAHTAR = e.CIKTI / 'e3_kor_anahtar.json'

def uyarlama(fn):
    s = inspect.getsource(fn)
    s = s.replace('("e1", "mevcut", "e2")', '("e1", "mevcut", "e2", "e3")')
    s = s.replace('"ABC"', '"ABCD"').replace('"C": ""', '"C": "", "D": ""')
    s = s.replace('E2 körlemeli okuma', 'E3 körlemeli okuma').replace('A, B ve C üç', 'A, B, C ve D dört')
    s = s.replace('e2_kor_', 'e3_kor_').replace('e2_karsilastirma.json', 'e3_karsilastirma.json')
    s = s.replace('anahtar ve metrikler gorulmeden', 'model eslestirme anahtari gorulmeden; toplu metrikler daha once goruldu')
    s = s.replace('Mevcut ve E1 onceki uretimleri yeniden kullanildi.', 'Mevcut, E1 ve E2 onceki uretimleri yeniden kullanildi.')
    ns = dict(vars(e))
    exec(compile(s, '<e3_blind>', 'exec'), ns)
    return ns[fn.__name__]

def main():
    p = argparse.ArgumentParser()
    p.add_argument('komut', choices=['kor','ac'])
    a = p.parse_args()
    assert set(e.MODELLER) == {'mevcut','e1','e2','e3'}
    if a.komut == 'kor':
        uyarlama(e.kor)()
    else:
        import json
        k = json.loads(e.KARARLAR.read_text(encoding='utf-8-sig'))['kararlar']
        assert len(k) == 15 and all(set(v) == set('ABCD') for v in k.values())
        uyarlama(e.ac)()

if __name__ == '__main__':
    main()
