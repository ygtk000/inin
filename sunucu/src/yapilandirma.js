// ÜRETİLDİ — elle düzenleme. Üretici: python3 kaynak/online_yapilandirma.py
// Kaynak: kaynak/denge/ekonomi.json ("online") + kaynak/app.js (V18B, V18BC, V18Z, V18H32, V18ZI, m7, V18T).
// teslimat.carpanTavan = 47.4106, şu çarpanların en büyüklerinin çarpımı:
//   zorluk V18DM en fazla (arazi+ceza+yavaşlatma): 2
//   ünvan V18TI en fazla: 1+0.02*17: 1.34
//   itibar en fazla: 1+0.04*4: 1.16
//   hızlı teslim bonusu: 1.2
//   seri en fazla: 1+seriTavan: 2
//   kask: 1.1
//   hava en fazla (Dn.pay): 1.3
//   gece js(): 1.15
//   puan >= 90: 1.15
//   etkinlik en fazla (final ders notu): 1.6
//   yağmurlu gece: 1.5
//   kargo modeli: 1.12
//   kendi dükkanın: 1.25
export const PBKDF2_YINELEME = 100000;
const yapilandirma = {
  "girisSinir": {
    "hata": 5,
    "saniye": 60
  },
  "buyumeVergisi": 0.09,
  "yetismeTavan": 0.5,
  "kampusSaatHizi": 9,
  "kampusBaslangicSaati": 8,
  "cevrimdisiTavanSaat": 8,
  "bostaDakika": 10,
  "baslangicPara": 500,
  "xpMesajTavan": 1000,
  "siklik": {
    "gunlukGorev": 4,
    "haftalikGorev": 3,
    "kuryeLigi": 2,
    "yaris": 30,
    "ariOdulu": [
      10,
      20,
      30,
      40
    ],
    "istasyonParkSaat": 10,
    "xpKampusSaat": 1500,
    "teslimSureBosluk": 10,
    "teslimSureBirikim": 900,
    "altinAri": 40
  },
  "teslimat": {
    "rotaOrani": 2.2,
    "minHiz": 40,
    "carpanTavan": 47.410553,
    "tur": {
      "kurye": {
        "taban": 45,
        "metre": 0.16,
        "frag": 22.0,
        "carpan": 1
      },
      "vip": {
        "taban": 160,
        "metre": 0.26,
        "frag": 35.0,
        "carpan": 1
      },
      "not": {
        "taban": 40,
        "metre": 0.14,
        "frag": 0,
        "carpan": 1.25
      },
      "sarj": {
        "taban": 60,
        "metre": 0.11,
        "frag": 0,
        "carpan": 1
      },
      "dengele": {
        "taban": 50,
        "metre": 0.1,
        "frag": 0,
        "carpan": 1
      }
    }
  },
  "carpismaEsik": 20,
  "carpismaAraSn": 30,
  "carpismaKoruma": {
    "x": -219,
    "z": 163,
    "yaricap": 60
  },
  "is": {
    "kuryeTaban": 45,
    "kuryeMetre": 0.16,
    "notTaban": 40,
    "notMetre": 0.14,
    "sarjTaban": 60,
    "sarjMetre": 0.11,
    "dengeTaban": 50,
    "dengeMetre": 0.1,
    "vipTaban": 160,
    "vipMetre": 0.26,
    "hizliBonus": 1.2,
    "seriAdim": 0.1,
    "seriTavan": 1.0,
    "kask": 1.1
  },
  "kira": {
    "acilis": 3,
    "dakika": 0.5,
    "passDakika": 0.2,
    "pass": 260
  },
  "xp": {
    "a": 90,
    "b": 42.2,
    "e": 1.25,
    "yatirimBolen": 16
  },
  "isletme": {
    "kat": {
      "otomat": [
        70,
        2.7,
        2
      ],
      "kucuk": [
        150,
        7.7,
        3
      ],
      "kafe": [
        250,
        11.3,
        4
      ],
      "berber": [
        200,
        8.0,
        4
      ],
      "kirtasiye": [
        250,
        9.2,
        5
      ],
      "kafeterya": [
        300,
        13.5,
        5
      ],
      "restoran": [
        400,
        17.2,
        6
      ],
      "zincir": [
        500,
        22.1,
        7
      ],
      "cowork": [
        300,
        10.4,
        8
      ],
      "magaza": [
        450,
        16.0,
        8
      ],
      "yikama": [
        350,
        14.1,
        8
      ],
      "market": [
        850,
        31.9,
        10
      ]
    },
    "seviyeCarpan": [
      1.0,
      1.1,
      1.22,
      1.36,
      1.52
    ],
    "yukseltme": [
      1.95,
      4.2,
      8.25,
      15.0
    ],
    "mudur": 0.5,
    "kasaSaat": 5,
    "mudurPayi": 0.88,
    "politika": [
      0.85,
      1,
      1.25
    ],
    "puan": [
      0.55,
      0.1
    ],
    "tazelik": 1.25,
    "itibarAdim": 0.05,
    "yogunluk": [
      {
        "kat": [
          "otomat",
          "kucuk",
          "kafe",
          "kafeterya",
          "restoran",
          "zincir",
          "cowork"
        ],
        "saat": [
          [
            11.5,
            14,
            1.5
          ],
          [
            8,
            10,
            1.25
          ],
          [
            18,
            20.5,
            1.2
          ]
        ],
        "diger": 0.85
      },
      {
        "kat": [
          "market"
        ],
        "saat": [
          [
            17,
            20,
            1.35
          ]
        ],
        "diger": 1
      }
    ],
    "acik": {
      "otomat": [
        0,
        24
      ],
      "kucuk": [
        7,
        22
      ],
      "kafe": [
        7.5,
        23
      ],
      "berber": [
        9,
        20
      ],
      "kirtasiye": [
        8,
        19
      ],
      "kafeterya": [
        8,
        20
      ],
      "restoran": [
        11,
        22.5
      ],
      "zincir": [
        7,
        22
      ],
      "cowork": [
        8,
        24
      ],
      "magaza": [
        9,
        19
      ],
      "yikama": [
        8,
        19
      ],
      "market": [
        8,
        21.5
      ]
    }
  },
  "filo": {
    "lisans": 500,
    "seviye": 9,
    "izin": {
      "m": 450,
      "f": 250,
      "d": 300,
      "t": 400
    },
    "scooterTaban": 200,
    "scooterArtis": 3,
    "bolgeMax": 8,
    "istasyon": 400,
    "gelirTaban": 7.03,
    "personel": {
      "sarj": [
        200,
        20
      ],
      "deng": [
        300,
        30
      ],
      "tekn": [
        250,
        20
      ]
    },
    "talep": {
      "f": {
        "saat": [
          [
            8.5,
            17.5,
            1.3
          ],
          [
            7.5,
            20,
            0.7
          ]
        ],
        "diger": 0.2
      },
      "d": {
        "saat": [
          [
            7,
            9.5,
            1.3
          ],
          [
            17,
            23.5,
            1.3
          ],
          [
            9.5,
            17,
            0.6
          ]
        ],
        "diger": 0.25
      },
      "m": {
        "saat": [
          [
            7.5,
            10,
            1.6
          ],
          [
            16.5,
            19.5,
            1.6
          ],
          [
            10,
            16.5,
            0.8
          ]
        ],
        "diger": 0.3
      },
      "t": {
        "saat": [
          [
            8,
            19,
            1.1
          ]
        ],
        "diger": 0.25
      }
    },
    "batarya": {
      "bosEsik": 0.03,
      "tuketim": 0.07,
      "istasyonSarj": 0.12,
      "sarjciEsik": 0.6,
      "sarjciSarj": 0.3,
      "yipranma": 0.012,
      "durumTaban": 0.4,
      "teknisyenOnarim": 0.05,
      "dengeleyici": 1.25,
      "itibarAdim": 0.05
    }
  },
  "garaj": {
    "model": {
      "retro": [
        750,
        8
      ],
      "sprint": [
        1300,
        9
      ],
      "dagci": [
        1100,
        9
      ],
      "kargo": [
        1700,
        10
      ]
    },
    "kozmetikCarpan": 0.94
  },
  "magaza": {
    "kask": 80,
    "tutacak": 60,
    "eldiven": 40,
    "canta": 100,
    "kendi": 1100,
    "cip": 350,
    "yukseltme": {
      "motor": [
        150,
        4
      ],
      "batt": [
        100,
        4
      ],
      "fren": [
        80,
        3
      ],
      "lastik": [
        100,
        3
      ],
      "susp": [
        150,
        3
      ]
    },
    "yukseltmeArtis": 1.7
  },
  "defter": {
    "Günlük görev": {
      "taban": 120,
      "svArtis": 0.08,
      "yuvarla": 5
    },
    "Haftalık görev": {
      "taban": 1500,
      "svArtis": 0.1,
      "yuvarla": 50
    },
    "Giriş ödülü": {
      "tavan": 1200
    },
    "Seri ödülü": {
      "tavan": 750
    },
    "Yarış ödülü": {
      "tavan": 300
    },
    "Kurye ligi ödülü": {
      "tavan": 3000
    },
    "Altın Arı": {
      "tavan": 75
    },
    "Arı ödülü": {
      "tavan": 5000
    },
    "Rozet: ": {
      "tavan": 20000,
      "onek": true
    },
    "İstasyon park indirimi": {
      "tavan": 3
    },
    "Bahşiş": {
      "tavan": 25
    }
  },
  "isletmeler": [
    {
      "id": "robean",
      "kat": "otomat",
      "pm": 1.1005136016383767,
      "zi": 4
    },
    {
      "id": "otokuzey",
      "kat": "otomat",
      "pm": 1.1322608163626864,
      "zi": 5
    },
    {
      "id": "sofra",
      "kat": "kucuk",
      "pm": 0.9450697765406221,
      "zi": 1
    },
    {
      "id": "simit",
      "kat": "kucuk",
      "pm": 0.9945911773527041,
      "zi": 0
    },
    {
      "id": "sariyer",
      "kat": "kucuk",
      "pm": 1.1096743744611741,
      "zi": 4
    },
    {
      "id": "tost",
      "kat": "kucuk",
      "pm": 0.9384675406990572,
      "zi": 2
    },
    {
      "id": "pisaco",
      "kat": "kucuk",
      "pm": 1.0400895197689533,
      "zi": 0
    },
    {
      "id": "faki",
      "kat": "kucuk",
      "pm": 0.9016770979017019,
      "zi": 0
    },
    {
      "id": "oses",
      "kat": "kucuk",
      "pm": 0.9632711438229308,
      "zi": 0
    },
    {
      "id": "pilavist",
      "kat": "kucuk",
      "pm": 1.0195606866804883,
      "zi": 0
    },
    {
      "id": "unkapani",
      "kat": "kucuk",
      "pm": 0.9409626957960426,
      "zi": 4
    },
    {
      "id": "kahve1773",
      "kat": "kafe",
      "pm": 1.0149074736237527,
      "zi": 1
    },
    {
      "id": "cabra",
      "kat": "kafe",
      "pm": 1.0695032687857746,
      "zi": 1
    },
    {
      "id": "mg",
      "kat": "kafe",
      "pm": 0.9878394549014047,
      "zi": 1
    },
    {
      "id": "caldo",
      "kat": "kafe",
      "pm": 0.8914557127747684,
      "zi": 0
    },
    {
      "id": "mekansal",
      "kat": "kafe",
      "pm": 1.0396483935089782,
      "zi": 3
    },
    {
      "id": "golet",
      "kat": "kafe",
      "pm": 0.8869966887496412,
      "zi": 9
    },
    {
      "id": "dolunay",
      "kat": "kafe",
      "pm": 0.9470597302960232,
      "zi": 4
    },
    {
      "id": "starbucks",
      "kat": "zincir",
      "pm": 1.0874095950229092,
      "zi": 10
    },
    {
      "id": "espressolab",
      "kat": "zincir",
      "pm": 1.1188345765508712,
      "zi": 1
    },
    {
      "id": "moc",
      "kat": "zincir",
      "pm": 1.1121912276465447,
      "zi": 1
    },
    {
      "id": "coffy",
      "kat": "zincir",
      "pm": 0.8806232048291713,
      "zi": 4
    },
    {
      "id": "fanfan",
      "kat": "restoran",
      "pm": 0.9953330772323534,
      "zi": 3
    },
    {
      "id": "bestra",
      "kat": "restoran",
      "pm": 1.0147033256385476,
      "zi": 4
    },
    {
      "id": "kucukev",
      "kat": "restoran",
      "pm": 0.9619465428823605,
      "zi": 3
    },
    {
      "id": "selfis",
      "kat": "restoran",
      "pm": 1.0385163795156405,
      "zi": 4
    },
    {
      "id": "bigslice",
      "kat": "restoran",
      "pm": 1.1067409620853141,
      "zi": 6
    },
    {
      "id": "cajun",
      "kat": "restoran",
      "pm": 0.9297782686632127,
      "zi": 1
    },
    {
      "id": "cafe1773",
      "kat": "restoran",
      "pm": 1.0556757519673556,
      "zi": 1
    },
    {
      "id": "kafeterya1773",
      "kat": "kafeterya",
      "pm": 1.122640178310685,
      "zi": 4
    },
    {
      "id": "luqs",
      "kat": "kafeterya",
      "pm": 1.1064099170919508,
      "zi": 3
    },
    {
      "id": "kuzey",
      "kat": "kafeterya",
      "pm": 0.9288799447519704,
      "zi": 5
    },
    {
      "id": "osm",
      "kat": "kafeterya",
      "pm": 1.0812224551569671,
      "zi": 5
    },
    {
      "id": "migros",
      "kat": "market",
      "pm": 1.0081207885034382,
      "zi": 4
    },
    {
      "id": "sok",
      "kat": "market",
      "pm": 1.1107620878703892,
      "zi": 3
    },
    {
      "id": "a101",
      "kat": "market",
      "pm": 1.0640398602001369,
      "zi": 5
    },
    {
      "id": "satis1773",
      "kat": "magaza",
      "pm": 1.0460560195939617,
      "zi": 1
    },
    {
      "id": "gratis",
      "kat": "magaza",
      "pm": 0.9926680145645514,
      "zi": 4
    },
    {
      "id": "cantaylar",
      "kat": "kirtasiye",
      "pm": 1.038122306894511,
      "zi": 2
    },
    {
      "id": "goldenmert",
      "kat": "kirtasiye",
      "pm": 0.908134532738477,
      "zi": 0
    },
    {
      "id": "maslakbaski",
      "kat": "kirtasiye",
      "pm": 0.9086200223583728,
      "zi": 0
    },
    {
      "id": "hairplanet",
      "kat": "berber",
      "pm": 0.9415992689644918,
      "zi": 4
    },
    {
      "id": "otoyikama",
      "kat": "yikama",
      "pm": 1.1076408860227094,
      "zi": 3
    },
    {
      "id": "kovan",
      "kat": "cowork",
      "pm": 1.0748326078802348,
      "zi": 4
    }
  ],
  "bolgeler": [
    {
      "id": "rek",
      "tur": "m"
    },
    {
      "id": "med",
      "tur": "f"
    },
    {
      "id": "fen",
      "tur": "f"
    },
    {
      "id": "ins",
      "tur": "f"
    },
    {
      "id": "kut",
      "tur": "f"
    },
    {
      "id": "eef",
      "tur": "f"
    },
    {
      "id": "mad",
      "tur": "f"
    },
    {
      "id": "kiz",
      "tur": "d"
    },
    {
      "id": "ucak",
      "tur": "f"
    },
    {
      "id": "golet",
      "tur": "d"
    },
    {
      "id": "ari",
      "tur": "t"
    },
    {
      "id": "vadi",
      "tur": "d"
    },
    {
      "id": "kyk",
      "tur": "d"
    }
  ],
  "harita": {
    "minX": -870,
    "maxX": 1230,
    "minZ": -725,
    "maxZ": 755
  },
  "rozetler": {
    "ilk_surus": {
      "ad": "İlk sürüş",
      "para": 20,
      "xp": 10
    },
    "ilk_is": {
      "ad": "İlk teslimat",
      "para": 40,
      "xp": 20
    },
    "is10": {
      "ad": "Kurye çirağı",
      "para": 120,
      "xp": 40
    },
    "is50": {
      "ad": "Kampüs kuryesi",
      "para": 350,
      "xp": 80
    },
    "is150": {
      "ad": "Efsane kurye",
      "para": 900,
      "xp": 150
    },
    "km5": {
      "ad": "Yolun başı",
      "para": 50,
      "xp": 20
    },
    "km25": {
      "ad": "Yol kurdu",
      "para": 150,
      "xp": 50
    },
    "km100": {
      "ad": "Maratoncu",
      "para": 500,
      "xp": 120
    },
    "sv5": {
      "ad": "Yükselen yıldız",
      "para": 120,
      "xp": 0
    },
    "sv10": {
      "ad": "Usta sürücü",
      "para": 350,
      "xp": 0
    },
    "para1k": {
      "ad": "Cebin dolu",
      "para": 60,
      "xp": 20
    },
    "para10k": {
      "ad": "İNİN zengini",
      "para": 400,
      "xp": 100
    },
    "sarj5": {
      "ad": "Şarj ustası",
      "para": 100,
      "xp": 40
    },
    "hiz": {
      "ad": "Rüzgar gibi",
      "para": 40,
      "xp": 20
    },
    "kask": {
      "ad": "Önce güvenlik",
      "para": 30,
      "xp": 10
    },
    "kendi": {
      "ad": "Kendi scooter'ım",
      "para": 150,
      "xp": 50
    },
    "kesif5": {
      "ad": "Kâşif",
      "para": 60,
      "xp": 30
    },
    "kesif15": {
      "ad": "Kampüs rehberi",
      "para": 220,
      "xp": 80
    },
    "kesifall": {
      "ad": "Ayazağa'nın ta kendisi",
      "para": 600,
      "xp": 200
    },
    "seri5": {
      "ad": "Seri teslimat",
      "para": 120,
      "xp": 40
    },
    "seri10": {
      "ad": "Durdurulamaz",
      "para": 300,
      "xp": 80
    },
    "gece": {
      "ad": "Gece kuşu",
      "para": 50,
      "xp": 20
    },
    "yaris": {
      "ad": "Pist canavarı",
      "para": 80,
      "xp": 30
    },
    "v18biz1": {
      "ad": "İlk dükkan",
      "para": 200,
      "xp": 50
    },
    "v18biz10": {
      "ad": "Kampüs patronu",
      "para": 2000,
      "xp": 200
    },
    "v18biz44": {
      "ad": "Kampüsün sahibi",
      "para": 20000,
      "xp": 1000
    },
    "v18filo10": {
      "ad": "Filo patronu",
      "para": 1500,
      "xp": 150
    },
    "v18filo50": {
      "ad": "Mobilite devi",
      "para": 8000,
      "xp": 500
    },
    "v18ari10": {
      "ad": "Arı avcısı",
      "para": 300,
      "xp": 60
    },
    "v18ari40": {
      "ad": "Kovan tamam",
      "para": 3000,
      "xp": 300
    },
    "v18doc": {
      "ad": "Doçent",
      "para": 1500,
      "xp": 0
    },
    "v18prof": {
      "ad": "Profesör",
      "para": 3000,
      "xp": 0
    },
    "v18rektor": {
      "ad": "Rektör",
      "para": 10000,
      "xp": 0
    },
    "v18lig": {
      "ad": "Lig şampiyonu",
      "para": 1000,
      "xp": 150
    },
    "v18hayalet": {
      "ad": "Kendini geç",
      "para": 300,
      "xp": 60
    }
  },
  "isler": {
    "alis": [
      [
        "p39",
        350.5,
        223.4
      ],
      [
        "p48",
        963.7,
        -378.3
      ],
      [
        "p63",
        -399.2,
        -38.7
      ],
      [
        "p116",
        -137.9,
        84.4
      ],
      [
        "p117",
        -4,
        -233.8
      ],
      [
        "p185",
        -145.8,
        100.2
      ],
      [
        "p186",
        -303,
        55.2
      ],
      [
        "p220",
        -114.8,
        194.9
      ],
      [
        "p228",
        -377.6,
        77
      ],
      [
        "p230",
        -86.8,
        -52
      ],
      [
        "p232",
        -61.7,
        -86
      ],
      [
        "p233",
        2.3,
        -53.4
      ],
      [
        "p234",
        -243.1,
        45.6
      ],
      [
        "p235",
        -214.2,
        40.5
      ],
      [
        "p237",
        -73.7,
        -84
      ],
      [
        "p238",
        -179.5,
        166.2
      ],
      [
        "p240",
        -178,
        -340.2
      ],
      [
        "p241",
        -390.2,
        119
      ],
      [
        "p242",
        -25.1,
        -110.1
      ],
      [
        "p243",
        -82,
        -180.8
      ],
      [
        "p244",
        91.6,
        113
      ],
      [
        "p248",
        184.4,
        230
      ],
      [
        "p249",
        -250.3,
        -329.2
      ],
      [
        "yemekhane",
        -145.8,
        100.2
      ]
    ],
    "teslim": [
      [
        "p0",
        874.8,
        -339
      ],
      [
        "p1",
        981.7,
        -504.5
      ],
      [
        "p2",
        963.2,
        -435.5
      ],
      [
        "p3",
        957.2,
        -358.6
      ],
      [
        "p4",
        985.7,
        -502.3
      ],
      [
        "p5",
        -220.7,
        162.6
      ],
      [
        "p6",
        174.8,
        -71.1
      ],
      [
        "p7",
        -254.7,
        40.8
      ],
      [
        "p8",
        181,
        327.1
      ],
      [
        "p9",
        367.2,
        340
      ],
      [
        "p10",
        244.1,
        400.8
      ],
      [
        "p11",
        -214.3,
        -264.4
      ],
      [
        "p12",
        -86.8,
        -200.7
      ],
      [
        "p13",
        -145.9,
        98.9
      ],
      [
        "p14",
        550,
        -355.2
      ],
      [
        "p15",
        -185.1,
        478.4
      ],
      [
        "p16",
        -210.1,
        371.9
      ],
      [
        "p17",
        262.6,
        -97.1
      ],
      [
        "p18",
        262.8,
        -97.8
      ],
      [
        "p19",
        -565.2,
        128.6
      ],
      [
        "p20",
        726.1,
        -436.3
      ],
      [
        "p21",
        672,
        -417.5
      ],
      [
        "p22",
        685.6,
        -350.1
      ],
      [
        "p23",
        211.7,
        -151.9
      ],
      [
        "p24",
        -240.6,
        195.9
      ],
      [
        "p26",
        -165.3,
        152.5
      ],
      [
        "p27",
        -473.3,
        241
      ],
      [
        "p28",
        -66.1,
        -85.7
      ],
      [
        "p29",
        83.7,
        -232.8
      ],
      [
        "p30",
        74.1,
        -45.3
      ],
      [
        "p31",
        61.3,
        472
      ],
      [
        "p32",
        386.2,
        359.7
      ],
      [
        "p33",
        484.5,
        407.1
      ],
      [
        "p34",
        394.1,
        395.6
      ],
      [
        "p35",
        468.7,
        416.5
      ],
      [
        "p36",
        464.7,
        374.4
      ],
      [
        "p37",
        422.4,
        355.7
      ],
      [
        "p38",
        474.5,
        353.6
      ],
      [
        "p40",
        374.7,
        153.4
      ],
      [
        "p41",
        378,
        179.9
      ],
      [
        "p42",
        384.6,
        211.4
      ],
      [
        "p43",
        385.5,
        249
      ],
      [
        "p44",
        420.2,
        293.5
      ],
      [
        "p45",
        -572.7,
        -60.9
      ],
      [
        "p46",
        -548.8,
        -167.4
      ],
      [
        "p47",
        725.6,
        -269.6
      ],
      [
        "p49",
        965.1,
        -335.4
      ],
      [
        "p50",
        -385.7,
        294.6
      ],
      [
        "p51",
        -356.9,
        312.4
      ],
      [
        "p52",
        -292.3,
        321.2
      ],
      [
        "p53",
        -275.4,
        329.6
      ],
      [
        "p54",
        -384.3,
        366.3
      ],
      [
        "p55",
        -315.9,
        385.2
      ],
      [
        "p56",
        892.9,
        -221.4
      ],
      [
        "p57",
        1019,
        -170.4
      ],
      [
        "p58",
        -363,
        330.1
      ],
      [
        "p60",
        336.7,
        -246
      ],
      [
        "p61",
        415.7,
        -270.5
      ],
      [
        "p62",
        411.7,
        319.3
      ],
      [
        "p64",
        -305.7,
        -321.9
      ],
      [
        "p65",
        556.6,
        -364.6
      ],
      [
        "p66",
        -36.6,
        177.4
      ],
      [
        "p84",
        -277.9,
        -192
      ],
      [
        "p85",
        16.3,
        196.7
      ],
      [
        "p86",
        546,
        -163
      ],
      [
        "p94",
        -741.5,
        -148.9
      ],
      [
        "p95",
        -475.5,
        209.2
      ],
      [
        "p96",
        -86.2,
        210.9
      ],
      [
        "p104",
        -174.1,
        190.1
      ],
      [
        "p108",
        126.5,
        216.9
      ],
      [
        "p109",
        -247.9,
        -23.1
      ],
      [
        "p110",
        91.1,
        301.8
      ],
      [
        "p111",
        -121.4,
        392
      ],
      [
        "p112",
        16.9,
        381.9
      ],
      [
        "p113",
        -459.6,
        155.8
      ],
      [
        "p114",
        42.6,
        226.4
      ],
      [
        "p115",
        60.2,
        292.5
      ],
      [
        "p118",
        329.4,
        229.1
      ],
      [
        "p119",
        -292.4,
        232.4
      ],
      [
        "p120",
        201.7,
        200.8
      ],
      [
        "p122",
        -452.9,
        304.7
      ],
      [
        "p123",
        -306.2,
        -114.4
      ],
      [
        "p124",
        915,
        581
      ],
      [
        "p125",
        -365,
        156.2
      ],
      [
        "p126",
        -363.8,
        156.3
      ],
      [
        "p127",
        -337.8,
        151.7
      ],
      [
        "p128",
        -343,
        184.8
      ],
      [
        "p129",
        253.3,
        122
      ],
      [
        "p130",
        87.8,
        74.1
      ],
      [
        "p131",
        181.6,
        101
      ],
      [
        "p132",
        -213.8,
        -186.1
      ],
      [
        "p133",
        -427.5,
        -4.9
      ],
      [
        "p134",
        90.2,
        -222.9
      ],
      [
        "p135",
        284,
        267.6
      ],
      [
        "p136",
        -9.1,
        -113.1
      ],
      [
        "p137",
        625,
        286.7
      ],
      [
        "p138",
        -134.6,
        237.7
      ],
      [
        "p139",
        -242.3,
        281.2
      ],
      [
        "p140",
        242.1,
        -228.7
      ],
      [
        "p141",
        360.7,
        -227.7
      ],
      [
        "p142",
        -83.1,
        -313.7
      ],
      [
        "p143",
        -31.2,
        13.5
      ],
      [
        "p145",
        -163.1,
        294.4
      ],
      [
        "p146",
        98.9,
        12.9
      ],
      [
        "p148",
        151.7,
        368.2
      ],
      [
        "p150",
        -117.8,
        413.5
      ],
      [
        "p151",
        420.1,
        346
      ],
      [
        "p152",
        -601.4,
        -245.1
      ],
      [
        "p153",
        61.5,
        546.4
      ],
      [
        "p154",
        608.2,
        -58.3
      ],
      [
        "p155",
        913.7,
        274.3
      ],
      [
        "p156",
        977.8,
        -537.2
      ],
      [
        "p157",
        967.8,
        -427.7
      ],
      [
        "p158",
        13,
        -216.6
      ],
      [
        "p159",
        10.4,
        -214.7
      ],
      [
        "p160",
        76.6,
        -222.1
      ],
      [
        "p161",
        80,
        -219.8
      ],
      [
        "p162",
        110.4,
        -229.9
      ],
      [
        "p163",
        97,
        -132.6
      ],
      [
        "p164",
        179.4,
        -152.2
      ],
      [
        "p165",
        163.3,
        -149
      ],
      [
        "p166",
        156.7,
        -144.6
      ],
      [
        "p167",
        246,
        85.3
      ],
      [
        "p168",
        254.2,
        122.3
      ],
      [
        "p169",
        256.5,
        165.8
      ],
      [
        "p170",
        276.7,
        202.2
      ],
      [
        "p171",
        306.9,
        195.7
      ],
      [
        "p172",
        339.6,
        186.7
      ],
      [
        "p173",
        253.8,
        123.1
      ],
      [
        "p174",
        350.2,
        119.6
      ],
      [
        "p175",
        350.8,
        149.6
      ],
      [
        "p176",
        994.1,
        572.2
      ],
      [
        "p177",
        -347.3,
        134.8
      ],
      [
        "p178",
        -512.9,
        2.7
      ],
      [
        "p182",
        -329.6,
        38.5
      ],
      [
        "p187",
        -127,
        224.2
      ],
      [
        "p200",
        860,
        -344.9
      ],
      [
        "p201",
        340,
        -148.4
      ],
      [
        "p202",
        -33.7,
        36.5
      ],
      [
        "p214",
        -308.2,
        -227.3
      ],
      [
        "p215",
        -248.3,
        -330.8
      ],
      [
        "p216",
        -281,
        -327.9
      ],
      [
        "p217",
        928.3,
        -165.3
      ],
      [
        "p227",
        -88.7,
        -53.7
      ],
      [
        "p229",
        -51.4,
        231.4
      ],
      [
        "p231",
        -316.1,
        -81.3
      ],
      [
        "p239",
        -183.8,
        -339.7
      ],
      [
        "p245",
        -63.3,
        -188.4
      ],
      [
        "p246",
        -164,
        -338.2
      ],
      [
        "p250",
        -257.7,
        -327.9
      ],
      [
        "kyk",
        994.1,
        572.2
      ],
      [
        "metro",
        -257.7,
        -327.9
      ],
      [
        "kutuphane",
        -220.7,
        162.6
      ],
      [
        "med",
        -66.1,
        -85.7
      ]
    ],
    "esya": [
      [
        "Döner",
        0.8
      ],
      [
        "Tost",
        0.5
      ],
      [
        "Çorba",
        2.2
      ],
      [
        "Kahve",
        1.8
      ],
      [
        "Pizza",
        1
      ],
      [
        "Börek",
        0.7
      ],
      [
        "Sütlaç",
        1.6
      ]
    ],
    "vip": [
      "Profesörün maketi",
      3.5
    ]
  }
};
export default yapilandirma;
