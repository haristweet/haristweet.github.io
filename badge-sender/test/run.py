"""模擬バッジ（mock.js）に送り、届いたデータを組み立て直して確かめる。
使い方: python3 badge-sender/test/run.py （playwright と Pillow が要る）"""
import base64, io, pathlib, struct, tempfile
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
URL = (HERE.parent / "index.html").resolve().as_uri()
TMP = pathlib.Path(tempfile.mkdtemp())

def picture(i):
    im = Image.new("RGB", (640, 400), (20, 60, 140))
    ImageDraw.Draw(im).pieslice((170, 50, 470, 350), i * 36, i * 36 + 90, fill=(240, 190, 40))
    return im

picture(0).save(TMP / "a.png")
fs = [picture(i) for i in range(10)]
fs[0].save(TMP / "a.gif", save_all=True, append_images=fs[1:], duration=100, loop=0)

def frames(raw):
    """届いたデータのコマ数を返す。形式が違えば落ちる"""
    assert raw[:17] == b'{"type":5,"data":' and raw[-1:] == b"}"
    p = raw[17:-1]
    magic, meta, n, _ = struct.unpack_from("<IIII", p)
    assert magic == 0x12345678 and meta == 24 + 16 * n
    assert struct.unpack_from("<I", p, 28)[0] == len(p) - 1
    offs = [struct.unpack_from("<I", p, 44 + 16 * i)[0] for i in range(n)]
    for i, o in enumerate(offs):
        me, nxt, kind, _, _, w, h, at, size, _, _ = struct.unpack_from("<IIBBhhhiiii", p, o)
        assert (me, nxt, kind, w, h, at) == (o, offs[(i + 1) % n], 11, 368, 368, o + 32)
        im = Image.open(io.BytesIO(p[at:at + size])); im.load()
        assert im.size == (368, 368)
    return n

CASES = [  # 名前, ファイル, 模擬バッジの設定, 期待するコマ数（None は送れないのが正しい）
    ("静止画", "a.png", {}, 1),
    ("GIF", "a.gif", {}, 10),
    ("応答を待つ方式", "a.png", {"mode": 0}, 1),
    ("応答を待つ方式で途中が失敗（抜けたまま完了になる不具合があった）", "a.png", {"mode": 0, "failAt": 6}, 1),
    ("応答を待つ方式で最初が失敗", "a.png", {"mode": 0, "failAt": 1}, 1),
    ("待たない方式で途中が失敗", "a.png", {"failAt": 9}, 1),
    ("空き不足", "a.png", {"free": 65}, None),
    ("途中で切断", "a.png", {"dropAt": 5}, None),
    ("つながらない", "a.png", {"noconn": True}, None),
]
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name, file, conf, want in CASES:
        p = b.new_page(); errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.add_init_script(path=HERE / "mock.js"); p.goto(URL)
        p.set_input_files("#file", TMP / file)
        p.wait_for_selector("#send:enabled"); p.wait_for_timeout(400)
        p.evaluate("c => Object.assign(B, c)", conf); p.click("#send")
        p.wait_for_function("document.querySelector('#send').textContent === 'バッジに送る'", timeout=60000)
        done = p.inner_text("#status").startswith("送り終わりました")
        assert not errors and done == (want is not None), (name, p.inner_text("#status"), errors)
        if want: assert frames(base64.b64decode(p.evaluate("B.data()"))) == want and p.evaluate("B.bad") == 0, name
        print("ok", name); p.close()
    b.close()
