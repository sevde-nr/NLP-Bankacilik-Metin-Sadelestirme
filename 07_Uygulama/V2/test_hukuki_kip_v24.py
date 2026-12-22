import unittest

from hukuki_kontrol import hukuki_kontrol


ORNEKLER = [
    (
        "Banka talep edebilir.",
        "Banka talep eder.", False
    ),
    (
        "Banka feshedebilecektir.",
        "Banka feshedebilir.", True
    ),
    (
        "Banka isteyebilecektir.",
        "Banka isteyebilir.", True
    ),
    (
        "Banka talep edebiliriz.",
        "Banka talep edebilir.", False
    ),
    (
        "M\u00fc\u015fteri \u00f6demek zorundad\u0131r.",
        "M\u00fc\u015fteri \u00f6deyebilir.", False
    ),
    (
        "Banka \u00fccret alamaz.",
        "Banka \u00fccret alabilir.", False
    ),
    (
        "M\u00fc\u015fterinin cayma hakk\u0131 sakl\u0131d\u0131r.",
        "M\u00fc\u015fteri cayabilir.", True
    ),
    (
        "Banka feshetme yetkisine sahiptir.",
        "Banka feshedebilir.", True
    ),
    (
        "M\u00fc\u015fteri borcunu \u00f6demelidir.",
        "M\u00fc\u015fteri borcunu \u00f6demek zorundad\u0131r.", True
    ),
    (
        "Banka hesab\u0131 kapatabilir.",
        "Banka hesab\u0131 kapatmal\u0131d\u0131r.", False
    ),
    (
        "Banka hesab\u0131 kapatamaz.",
        "Banka hesab\u0131 kapat\u0131r.", False
    ),
    (
        "Banka feshedebilir. M\u00fc\u015fteri \u00f6demelidir.",
        "Banka feshetmelidir. M\u00fc\u015fteri \u00f6deyebilir.",
        False
    ),
    (
        "Banka hesab\u0131 kapatabilir.",
        "Banka hesab\u0131 kapatabilecektir.", True
    ),
    (
        "Tutar 8300 TL ve alt\u0131 olmal\u0131d\u0131r.",
        "Tutar en fazla 8300 TL olmal\u0131d\u0131r.", True
    ),
    (
        "Tutar en fazla 8300 TL olmal\u0131d\u0131r.",
        "Tutar en az 8300 TL olmal\u0131d\u0131r.", False
    ),
    (
        "Banka feshedebilir. M\u00fc\u015fteri \u00f6demelidir.",
        "M\u00fc\u015fteri \u00f6demelidir. Banka feshedebilir.",
        True
    ),
    (
        "Banka hesab\u0131 kapatabilir. M\u00fc\u015fteri \u00f6demelidir.",
        "Banka hesab\u0131 kapatmal\u0131d\u0131r. M\u00fc\u015fteri \u00f6deyebilir.",
        False
    ),
    (
        "Banka hesab\u0131 kapatamaz.",
        "Banka hesab\u0131 kapatamaz.", True
    ),
    (
        "Banka bildirim yapabilir.",
        "Banka bildirim yapmal\u0131d\u0131r.", False
    ),
    (
        "Banka hesab\u0131 kapatabilir.",
        "Banka hesab\u0131 kapatabilir.", True
    ),
]


class HukukiKipV24Testleri(unittest.TestCase):
    pass


def test_uret(kaynak, tahmin, beklenen):

    def test(self):
        sonuc = hukuki_kontrol(kaynak, tahmin)
        self.assertEqual(
            sonuc["basarili"], beklenen,
            msg=str(sonuc)
        )

    return test


for i, ornek in enumerate(ORNEKLER, 1):
    setattr(
        HukukiKipV24Testleri,
        f"test_{i:02d}_hukuki_kip",
        test_uret(*ornek)
    )


if __name__ == "__main__":
    unittest.main()
