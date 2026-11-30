# ININ_Kampus.apk'yı günceller: içindeki assets/index.html'i depodaki index.html ile değiştirir,
# sürüm kodunu/adını yükseltir, hizalar (zipalign) ve imzalar (apksigner, v2+v3).
#
# Kullanım:
#   APK_KEYSTORE=/yol/inin-apk.jks APK_PASS=... BUILD_TOOLS=/yol/android-14 \
#     python3 kaynak/apk.py 2.1.0
# BUILD_TOOLS: Android build-tools klasörü (zipalign ve apksigner içerir),
#   ör. https://dl.google.com/android/repository/build-tools_r34-linux.zip içindeki android-14/.
# Anahtar dosyası ve şifresi ASLA depoya eklenmez.
import os, re, shutil, struct, subprocess, sys, tempfile, zipfile

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APK = os.path.join(R, 'ININ_Kampus.apk')
ver = sys.argv[1] if len(sys.argv) > 1 else None
ks, pw, bt = os.environ.get('APK_KEYSTORE'), os.environ.get('APK_PASS'), os.environ.get('BUILD_TOOLS')
if not (ver and ks and pw and bt):
    sys.exit(__doc__ or 'APK_KEYSTORE, APK_PASS, BUILD_TOOLS ve sürüm adı gerekli')

ANDROID_VERSION_CODE = 0x0101021B
ANDROID_VERSION_NAME = 0x0101021C


def patch_manifest(data, new_name):
    """İkili AndroidManifest.xml: versionCode +1, versionName = new_name (aynı uzunlukta olmalı)."""
    data = bytearray(data)
    # kaynak kimliği tablosu (RES_XML_RESOURCE_MAP_TYPE = 0x0180)
    off = 8
    resmap = []
    strpool = None
    while off < len(data):
        typ, hsz, sz = struct.unpack_from('<HHI', data, off)
        if typ == 0x0001:
            strpool = off
        if typ == 0x0180:
            resmap = list(struct.unpack_from('<%dI' % ((sz - 8) // 4), data, off + 8))
        if typ == 0x0102:   # START_ELEMENT
            name_idx = struct.unpack_from('<I', data, off + 16 + 4)[0]
            attr_start, attr_size, attr_count = struct.unpack_from('<HHH', data, off + 16 + 8)
            if attr_count:
                for i in range(attr_count):
                    a = off + 16 + attr_start + i * attr_size
                    an = struct.unpack_from('<I', data, a + 4)[0]
                    rid = resmap[an] if an < len(resmap) else 0
                    if rid == ANDROID_VERSION_CODE:
                        dtype = data[a + 15]
                        assert dtype == 0x10, 'versionCode tamsayı değil'
                        old = struct.unpack_from('<I', data, a + 16)[0]
                        struct.pack_into('<I', data, a + 16, old + 1)
                        print('versionCode', old, '->', old + 1)
                    if rid == ANDROID_VERSION_NAME:
                        si = struct.unpack_from('<I', data, a + 8)[0]
                        # dize havuzunda UTF-16 ya da UTF-8 dizeyi aynı uzunlukta değiştir
                        sc, = struct.unpack_from('<I', data, strpool + 8)
                        flags, = struct.unpack_from('<I', data, strpool + 16)
                        sstart, = struct.unpack_from('<I', data, strpool + 20)
                        so, = struct.unpack_from('<I', data, strpool + 28 + si * 4)
                        p = strpool + sstart + so
                        if flags & 0x100:   # UTF-8
                            n = data[p + 1]
                            old = data[p + 2:p + 2 + n].decode()
                            assert len(new_name) == n, f'sürüm adı {old!r} ile aynı uzunlukta olmalı'
                            data[p + 2:p + 2 + n] = new_name.encode()
                        else:
                            n, = struct.unpack_from('<H', data, p)
                            old = data[p + 2:p + 2 + 2 * n].decode('utf-16le')
                            assert len(new_name) == n, f'sürüm adı {old!r} ile aynı uzunlukta olmalı'
                            data[p + 2:p + 2 + 2 * n] = new_name.encode('utf-16le')
                        print('versionName', old, '->', new_name)
        off += sz if typ not in (0x0003,) else hsz
    return bytes(data)


tmp = tempfile.mkdtemp()
try:
    raw = os.path.join(tmp, 'raw.apk')
    with zipfile.ZipFile(APK) as zi, zipfile.ZipFile(raw, 'w') as zo:
        for i in zi.infolist():
            if i.filename.startswith('META-INF/'):
                continue
            d = zi.read(i.filename)
            if i.filename == 'assets/index.html':
                d = open(os.path.join(R, 'index.html'), 'rb').read()
            if i.filename == 'AndroidManifest.xml':
                d = patch_manifest(d, ver)
            n = zipfile.ZipInfo(i.filename, date_time=i.date_time)
            n.compress_type = i.compress_type
            n.external_attr = i.external_attr
            zo.writestr(n, d)
    al = os.path.join(tmp, 'aligned.apk')
    subprocess.run([os.path.join(bt, 'zipalign'), '-p', '-f', '4', raw, al], check=True)
    out = os.path.join(tmp, 'signed.apk')
    subprocess.run([os.path.join(bt, 'apksigner'), 'sign', '--ks', ks, '--ks-pass', 'env:APK_PASS', '--key-pass', 'env:APK_PASS',
                    '--v1-signing-enabled', 'false', '--v2-signing-enabled', 'true', '--v3-signing-enabled', 'true',
                    '--out', out, al], check=True)
    subprocess.run([os.path.join(bt, 'apksigner'), 'verify', out], check=True)
    shutil.copy(out, APK)
    print('ININ_Kampus.apk güncellendi:', os.path.getsize(APK), 'bayt')
finally:
    shutil.rmtree(tmp, ignore_errors=True)
