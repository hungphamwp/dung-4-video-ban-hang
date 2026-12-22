# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["faster-whisper==1.2.1", "ctranslate2==4.9.4", "av==19.1.0", "numpy==2.5.5", "imageio-ffmpeg==0.8.2", "pillow==13.0.0"]
# ///
"""Dựng nhiều bản video bán hàng dọc 1080x1920 từ 1 video quay liền.

  uv run dung_video.py phan-tich <video> [--ra THƯ_MỤC] [--model large-v3-turbo]
  uv run dung_video.py dung <ke-hoach.json> [--chi TÊN_BẢN]

Không cần cài ffmpeg hay Python riêng: uv tự tải. Video gốc không bao giờ bị sửa.
"""
import argparse, json, re, subprocess, sys, tempfile
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

for luong in (sys.stdout, sys.stderr):
    luong.reconfigure(encoding="utf-8", errors="replace")

FF = imageio_ffmpeg.get_ffmpeg_exe()
FONT = Path(__file__).resolve().parent.parent / "font"
W, H, FPS = 1080, 1920, 30
LE = 120            # chừa 2 bên, tránh cột nút bên phải của TikTok
Y_TIEU_DE = 245     # chân dòng nhỏ của tiêu đề
Y_PHU_DE = 1400     # chân dòng cuối của phụ đề, phía trên vùng mô tả của TikTok
MONT, PLAY, ANTON, PHUDU, BVN = ("Montserrat.ttf", "PlayfairDisplay-Italic.ttf", "Anton.ttf",
                                 "Phudu.ttf", "BeVietnamPro-ExtraBold.ttf")
# mỗi kiểu: dòng nhỏ, dòng lớn (font, độ đậm, cỡ tối đa, viết hoa), phụ đề (font, độ đậm, cỡ, viết hoa), màu nhấn
KIEU = {
    "gon": ((MONT, 600, 62, False), (MONT, 900, 112, False), (MONT, 800, 66, False), "#FFE27A"),
    "tap-chi": ((PLAY, 600, 90, False), (MONT, 900, 140, True), (MONT, 800, 66, False), "#FFC9A3"),
    "tre": ((PHUDU, 700, 88, True), (PHUDU, 900, 140, True), (PHUDU, 700, 78, True), "#FF9DBB"),
    "dam": ((PLAY, 600, 86, False), (ANTON, None, 168, True), (BVN, None, 68, False), "#FFE27A"),
}


def loi(s):
    sys.exit("LỖI: " + s)


def ff(*a):
    r = subprocess.run([FF, "-hide_banner", "-nostdin", "-y", *map(str, a)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        loi("ffmpeg báo:\n" + r.stderr[-1800:])
    return r.stderr


def thong_tin(video):
    r = subprocess.run([FF, "-hide_banner", "-i", str(video)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace").stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r)
    if not m or "Video:" not in r:
        loi(f"không đọc được video {video}")
    dai = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    return {"dai": round(dai, 2), "co_tieng": "Audio:" in r,
            "hdr": bool(re.search(r"arib-std-b67|smpte2084", r))}


def anh_luoi(video, dai, ra, so=12, cot=6):
    """Ghép các khung hình cách đều thành 1 ảnh, có ghi mốc giây."""
    font = ImageFont.truetype(str(FONT / "BeVietnamPro-Bold.ttf"), 26)
    anh = []
    with tempfile.TemporaryDirectory() as tam:
        for i in range(so):
            t = dai * (i + 0.5) / so
            f = Path(tam) / f"{i}.jpg"
            ff("-ss", f"{t:.2f}", "-i", video, "-frames:v", 1, "-vf", "scale=300:-2", f)
            im = Image.open(f).convert("RGB")
            d = ImageDraw.Draw(im)
            d.rectangle((0, 0, 100, 38), fill="black")
            d.text((8, 3), f"{t:.1f}s", font=font, fill="white")
            anh.append(im)
    w, h = anh[0].size
    luoi = Image.new("RGB", (w * cot, h * -(-so // cot)))
    for i, im in enumerate(anh):
        luoi.paste(im, (i % cot * w, i // cot * h))
    luoi.save(ra, quality=88)


def chia_dong(tu):
    """Gom từ thành dòng phụ đề ngắn, ngắt ở dấu câu hoặc chỗ nghỉ."""
    dong, nhom = [], []
    def xa():
        if nhom:
            dong.append({"tu": round(nhom[0][0], 2), "den": round(nhom[-1][1], 2),
                         "chu": " ".join(x[2] for x in nhom)})
            nhom.clear()
    for a, b, c in tu:
        if nhom and (a - nhom[-1][1] > 0.35 or c[0].isupper() or len(" ".join(x[2] for x in nhom) + c) > 27):
            xa()
        nhom.append((a, b, c))
        if c[-1] in ".,!?;:":
            xa()
    xa()
    return dong


def phan_tich(a):
    video = Path(a.video).expanduser().resolve()
    if not video.is_file():
        loi(f"không thấy file {video}")
    tt = thong_tin(video)
    ra = Path(a.ra).expanduser().resolve() if a.ra else video.parent / f"{video.stem}-4-ban"
    ra.mkdir(parents=True, exist_ok=True)
    f_pd = ra / "phu-de.json"
    if f_pd.exists() and not a.lam_lai:
        loi(f"đã có {f_pd} (có thể đã sửa chính tả). Thêm --lam-lai nếu muốn nhận giọng lại.")
    anh_luoi(video, tt["dai"], ra / "khung-hinh.jpg", so=18)
    dong = []
    if tt["co_tieng"]:
        from faster_whisper import WhisperModel
        print("Đang nhận giọng nói (lần đầu phải tải bộ nhận giọng, hơi lâu)...", flush=True)
        m = WhisperModel(a.model, device="cpu", compute_type="int8")
        # tự tách tiếng bằng ffmpeg, không qua thư viện av (hay lệch phiên bản)
        r = subprocess.run([FF, "-v", "error", "-nostdin", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
                            "-f", "f32le", "-"], capture_output=True)
        if r.returncode:
            loi("không tách được tiếng: " + r.stderr.decode("utf-8", "replace")[-500:])
        doan, _ = m.transcribe(np.frombuffer(r.stdout, np.float32), language=a.ngon_ngu, word_timestamps=True, vad_filter=True,
                               condition_on_previous_text=False)
        tu = [(round(float(w.start), 2), round(float(w.end), 2), w.word.strip())
              for d in doan for w in d.words or [] if w.word.strip()]
        (ra / "tung-tu.json").write_text(json.dumps(tu, ensure_ascii=False), encoding="utf-8")
        dong = chia_dong(tu)
    f_pd.write_text(json.dumps(dong, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({**tt, "video": str(video), "thu_muc": str(ra), "so_dong": len(dong)}, ensure_ascii=False))
    for d in dong:
        print(f"{d['tu']:7.2f} - {d['den']:7.2f}  {d['chu']}")
    if not dong:
        print("Video không có lời nói: chọn đoạn theo khung-hinh.jpg.")


def xuong_dong(chu, font, rong):
    """Xuống dòng cân 2 bên, không để rơi 1 từ lẻ ở dòng cuối."""
    def chia(doan, r):
        ra, dong = [], ""
        for t in doan.split():
            thu = f"{dong} {t}".strip()
            if dong and font.getlength(thu) > r:
                ra.append(dong)
                dong = t
            else:
                dong = thu
        return ra + [dong] if dong else ra
    ra = []
    for doan in chu.split("\n"):
        tot = chia(doan, rong)
        r = rong
        while len(tot) > 1 and r > 200:
            r -= 20
            thu = chia(doan, r)
            if len(thu) > len(tot) or max(map(font.getlength, thu)) > r:
                break
            tot = thu
        ra += tot
    return ra


@lru_cache(None)
def phong(ten, dam, co):
    f = ImageFont.truetype(str(FONT / ten), co)
    if dam:
        f.set_variation_by_axes([dam])
    return f


def vua(chu, kieu, rong):
    """Font lớn nhất (không quá cỡ tối đa) để cả dòng nằm trong bề rộng."""
    ten, dam, co, hoa = kieu
    chu = chu.upper() if hoa else chu
    while co > 40 and phong(ten, dam, co).getlength(chu) > rong:
        co -= 2
    return chu, phong(ten, dam, co), co


@lru_cache(None)
def manh(chu, f, mau):
    """1 mảnh chữ có bóng mềm. Trả về ảnh và vị trí gốc (trái, chân chữ) trong ảnh."""
    le = 44
    len_tren = int(f.size * 1.45)
    im = Image.new("RGBA", (int(f.getlength(chu)) + 2 * le, len_tren + int(f.size * 0.5) + le))
    bong = Image.new("RGBA", im.size)
    ImageDraw.Draw(bong).text((le, len_tren + 5), chu, font=f, fill=(0, 0, 0, 200), anchor="ls",
                              stroke_width=3, stroke_fill=(0, 0, 0, 200))
    im.alpha_composite(bong.filter(ImageFilter.GaussianBlur(9)))
    ImageDraw.Draw(im).text((le, len_tren), chu, font=f, fill=mau, anchor="ls")
    return im, le, len_tren


def dan(khung, chu, f, mau, x, y, to=1.0, mo=1.0):
    """Dán chữ: x là mép trái, y là chân chữ; phóng quanh tâm chữ."""
    im, gx, gy = manh(chu, f, mau)
    rong = f.getlength(chu)
    if to != 1:
        im = im.resize((max(1, round(im.width * to)), max(1, round(im.height * to))), Image.LANCZOS)
    if mo < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0, mo))))
    tam_y = y - f.size * 0.35
    px = round(x + rong / 2 - (gx + rong / 2) * to)
    py = round(tam_y - (gy - f.size * 0.35) * to)
    khung.alpha_composite(im, (max(0, px), max(0, py)), (max(0, -px), max(0, -py)))


def em(t):
    """Chuyển động chậm dần, t từ 0 đến 1."""
    return 1 - (1 - min(1, max(0, t))) ** 3


def bat(t):
    """Độ phóng của 1 từ vừa bật ra."""
    return 1.0 if t >= 0.16 else 0.78 + 0.30 * em(t / 0.08) if t < 0.08 else 1.08 - 0.08 * (t - 0.08) / 0.08


def moc_tung_tu(p, tung_tu):
    """Giây bắt đầu của từng từ trong 1 dòng; đã sửa chữ làm lệch số từ thì chia theo độ dài."""
    chu = p["chu"].split()
    goc = [w[0] for w in tung_tu if p["tu"] - 0.06 <= w[0] < p["den"] - 0.02]
    if len(goc) == len(chu):
        return goc
    tong, ra, dem = sum(len(c) + 1 for c in chu), [], 0
    for c in chu:
        ra.append(p["tu"] + (p["den"] - p["tu"]) * dem / tong)
        dem += len(c) + 1
    return ra


class LopChu:
    """Vẽ lớp chữ động trong suốt theo thời gian."""

    def __init__(self, kieu, phu_de, tieu_de, nhan):
        self.nho, self.lon, (ten, dam, co, self.hoa), self.nhan_mau = KIEU[kieu]
        self.f = phong(ten, dam, co)
        self.cao = int(co * 1.32)
        self.phu_de = [self.xep(*x) for x in phu_de]
        self.tieu_de, self.nhan = tieu_de, nhan
        self.trong = Image.new("RGBA", (W, H)).tobytes()

    def xep(self, t1, t2, chu, moc):
        chu = chu.upper() if self.hoa else chu
        dong, ra, i = xuong_dong(chu, self.f, W - 2 * LE), [], 0
        for k, d in enumerate(dong):
            x = (W - self.f.getlength(d)) / 2
            y = Y_PHU_DE - self.cao * (len(dong) - 1 - k)
            tu = d.split()
            for j, c in enumerate(tu):
                ra.append((c.strip(",;:"), x + self.f.getlength(" ".join(tu[:j]) + (" " if j else "")), y, moc[i]))
                i += 1
        return t1, t2, ra

    def ve_tieu_de(self, k, t, t1, t2, chu, mui_ten):
        # tiêu đề đầu video hiện sẵn từ khung đầu để dùng làm ảnh bìa
        a, ra = t - t1 + (0.45 if t1 == 0 else 0), min(1, (t2 - t) / 0.2)
        dong = [x.strip() for x in chu.split("\n") if x.strip()]
        y = Y_TIEU_DE
        for i, d in enumerate(dong):
            lon = i == len(dong) - 1
            c, f, co = vua(d, self.lon if lon else self.nho, W - 2 * 90)
            if i:
                y += int(co * (1.16 if lon else 1.1))
            v = em((a - i * 0.09) / 0.3)
            if v > 0:
                dan(k, c, f, self.nhan_mau if lon and mui_ten else "#FFFFFF", (W - f.getlength(c)) / 2,
                    y + (1 - v) * 46, 0.9 + 0.1 * v, v * ra)
        if mui_ten:     # mũi tên nhún, chỉ xuống góc trái nơi đặt giỏ hàng
            v = em((a - 0.25) / 0.3) * ra
            if v > 0:
                n = 14 * abs(((a * 1.6) % 1) * 2 - 1)
                m = Image.new("RGBA", (200, 200))
                d = ImageDraw.Draw(m)
                for mau, day in (((0, 0, 0, 90), 22), ((255, 255, 255, 255), 13)):
                    d.line((150, 40, 52, 146), fill=mau, width=day)
                    d.line((52, 78, 50, 148, 122, 146), fill=mau, width=day, joint="curve")
                m.putalpha(m.getchannel("A").point(lambda q: int(q * v)))
                k.alpha_composite(m, (int(70 - n), int(1430 + n)))

    def ve_nhan(self, k, t, n):
        """Nhãn chỉ chi tiết sản phẩm: chấm tròn, nét mảnh, chữ."""
        a, ra = t - n["t1"], min(1, (n["t2"] - t) / 0.2)
        v = em(a / 0.35)
        x, y = n["x"] * W, n["y"] * H
        phai = n.get("huong", "phai") == "phai"
        l = Image.new("RGBA", (W, H))
        d = ImageDraw.Draw(l)
        r = 20 + 14 * ((a * 1.1) % 1)
        d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, int(200 * (1 - (a * 1.1) % 1))), width=4)
        d.ellipse((x - 11, y - 11, x + 11, y + 11), fill="#FFFFFF")
        dx, dy = (90 if phai else -90) * v, -90 * v
        f = phong(MONT, 700, 46)
        rong = f.getlength(n["chu"]) + 20
        cuoi = x + dx + (rong if phai else -rong) * v
        d.line((x, y, x + dx, y + dy, cuoi, y + dy), fill="#FFFFFF", width=4, joint="curve")
        l.putalpha(l.getchannel("A").point(lambda q: int(q * ra)))
        k.alpha_composite(l)
        dan(k, n["chu"], f, "#FFFFFF", min(x + dx, x + dx + (rong if phai else -rong)) + 10, y + dy - 18,
            1, em((a - 0.2) / 0.3) * ra)

    def khung(self, t):
        td = [x for x in self.tieu_de if x[0] <= t < x[1]]
        nh = [x for x in self.nhan if x["t1"] <= t < x["t2"]]
        pd = [x for x in self.phu_de if x[0] <= t < x[1]]
        if not (td or nh or pd):
            return self.trong
        k = Image.new("RGBA", (W, H))
        for n in nh:
            self.ve_nhan(k, t, n)
        for x in td:
            self.ve_tieu_de(k, t, *x)
        for _, _, tu in pd[-1:]:
            da_noi = [i for i, w in enumerate(tu) if w[3] <= t]
            for i in da_noi:
                c, x, y, m = tu[i]
                dan(k, c, self.f, self.nhan_mau if i == da_noi[-1] else "#FFFFFF", x, y, bat(t - m))
        return k.tobytes()


def noi_mep(doan, phu_de, dai):
    """Nới mỗi đoạn tối đa 0.1s vào khoảng nghỉ cạnh đó để không cụt tiếng."""
    a, b = doan["tu"], doan["den"]
    truoc = max([p["den"] for p in phu_de if p["den"] <= a + 0.02], default=0)
    sau = min([p["tu"] for p in phu_de if p["tu"] >= b - 0.02], default=dai)
    return max(0, a - min(0.1, max(0, a - truoc) / 2)), min(dai, b + min(0.1, max(0, sau - b) / 2))


def kiem(kh, phu_de, dai):
    sai, nhac = [], []
    ten = [b.get("ten", "") for b in kh["ban"]]
    if len(set(ten)) != len(ten):
        sai.append("tên các bản bị trùng")
    for b in kh["ban"]:
        n = b.get("ten", "")
        if not re.fullmatch(r"[a-z0-9-]+", n):
            sai.append(f"tên bản '{n}' chỉ được dùng chữ thường không dấu, số và gạch ngang")
        if b.get("kieu", "gon") not in KIEU:
            sai.append(f"{n}: kiểu phải là một trong {', '.join(KIEU)}")
        if not 0.8 <= b.get("toc_do", 1) <= 1.3:
            sai.append(f"{n}: toc_do phải từ 0.8 đến 1.3")
        if not b.get("doan"):
            sai.append(f"{n}: chưa có đoạn nào")
        for d in b.get("doan", []):
            if not 0 <= d["tu"] < d["den"] <= dai + 0.05:
                sai.append(f"{n}: đoạn {d['tu']}-{d['den']} nằm ngoài video dài {dai}s")
            if not 1 <= d.get("zoom", 1) <= 1.6:
                sai.append(f"{n}: zoom phải từ 1 đến 1.6")
            for moc in (d["tu"], d["den"]):
                for p in phu_de:
                    if p["tu"] + 0.12 < moc < p["den"] - 0.12:
                        nhac.append(f"{n}: mốc {moc}s cắt giữa câu \"{p['chu']}\" ({p['tu']}-{p['den']})")
    if sai:
        loi("kế hoạch chưa đúng:\n- " + "\n- ".join(sai))
    for x in nhac:
        print("CẢNH BÁO:", x)


def nen_toi(f):
    """Làm tối nhẹ mép trên và vùng phụ đề để chữ nổi mà không cần viền dày."""
    cot = Image.new("L", (1, H))
    for y in range(H):
        cot.putpixel((0, y), int(max(0, 1 - y / 620) * 130 + max(0, (y - 1050) / (H - 1050)) * 150))
    den = Image.new("L", (W, H), 0)
    Image.merge("RGBA", (den, den, den, cot.resize((W, H)))).save(f)


def dung_ban(b, video, tt, phu_de, tung_tu, ra):
    toc = b.get("toc_do", 1)
    loc, noi, vao, chu, nhan, moc = [], "", [], [], [], 0.0
    hdr = ("zscale=t=linear:npl=100,format=gbrpf32le,tonemap=hable:desat=0,"
           "zscale=p=bt709:t=bt709:m=bt709:r=tv,format=yuv420p,") if tt["hdr"] else ""
    mau = "eq=contrast=1.06:saturation=1.08:gamma=1.04," if b.get("chinh_mau", True) else ""
    for i, d in enumerate(b["doan"]):
        s, e = noi_mep(d, phu_de, tt["dai"])
        z, x, y = d.get("zoom", 1), d.get("x", 0.5), d.get("y", 0.5)
        w2, h2 = round(W * z / 2) * 2, round(H * z / 2) * 2
        khung = max(1, round((e - s) / toc * FPS))      # làm tròn theo khung để tiếng và chữ không lệch dần
        dai = khung / FPS
        # máy quay trôi chậm vào hoặc ra, đầu mỗi đoạn cắt có 1 nhịp phóng nhẹ
        troi = f"0.05*on/{khung}" if i % 2 == 0 else f"0.05*(1-on/{khung})"
        zz = f"(1+{troi}" + (f"+0.07*exp(-on/3.5))" if i else ")")
        t0, t1 = f"W*{x}*(1-1/{zz})", f"W*{x}*(1-1/{zz})+W/{zz}"
        u0, u1 = f"H*0.4*(1-1/{zz})", f"H*0.4*(1-1/{zz})+H/{zz}"
        vao += ["-ss", f"{s:.3f}", "-t", f"{e - s + 0.1:.3f}", "-i", video]
        loc.append(f"[{i}:v:0]{hdr}hqdn3d=1.5:1.5:4:4,scale={w2}:{h2}:force_original_aspect_ratio=increase:flags=lanczos,"
                   f"crop={W}:{H}:(iw-ow)*{x}:(ih-oh)*{y},setsar=1,setpts=(PTS-STARTPTS)/{toc},fps={FPS},"
                   f"tpad=stop_mode=clone:stop_duration=1,trim=end_frame={khung},cas=0.4,{mau}"
                   f"perspective=x0='{t0}':y0='{u0}':x1='{t1}':y1='{u0}':x2='{t0}':y2='{u1}':x3='{t1}':y3='{u1}'"
                   f":interpolation=cubic:eval=frame,format=yuv420p[v{i}]")
        if tt["co_tieng"]:
            loc.append(f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,"
                       f"atempo={toc},apad,atrim=end={dai:.4f},afade=t=in:d=0.02,"
                       f"afade=t=out:st={max(0, dai - 0.03):.3f}:d=0.03[a{i}]")
        noi += f"[v{i}]" + (f"[a{i}]" if tt["co_tieng"] else "")
        ra_t = lambda t: moc + (t - s) / toc
        if b.get("phu_de", True):
            for p in phu_de:
                a1, b1 = max(p["tu"], d["tu"]), min(p["den"], d["den"])
                if b1 - a1 > 0.15 and p["chu"].strip():
                    chu.append([ra_t(a1), ra_t(b1), p["chu"], [ra_t(max(m, a1)) for m in moc_tung_tu(p, tung_tu)]])
        for n in d.get("nhan", []):
            nhan.append({**n, "t1": ra_t(n["tu"]), "t2": ra_t(n["den"])})
        moc += dai
    for i in range(len(chu) - 1):   # giữ dòng tới dòng sau để chữ không nháy
        if 0 < chu[i + 1][0] - chu[i][1] < 0.3:
            chu[i][1] = chu[i + 1][0]
    td = []
    if b.get("tieu_de"):
        td.append((0, min(b.get("tieu_de_giay", 3), moc), b["tieu_de"], False))
    if b.get("chu_cuoi"):
        td.append((max(0, moc - b.get("chu_cuoi_giay", 2.5)), moc + 1, b["chu_cuoi"], b.get("mui_ten", True)))
    lop = LopChu(b.get("kieu", "gon"), chu, td, nhan)

    n, am = len(b["doan"]), 1 if tt["co_tieng"] else 0
    loc.append(f"{noi}concat=n={n}:v=1:a={am}[g0]" + ("[am]" if am else ""))
    loc.append(f"[g0][{n}:v]overlay=0:0[g1];[g1][{n + 1}:v]overlay=0:0:eof_action=pass,format=yuv420p[g2]")
    if am:
        loc.append("[am]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[am2]")
    f_ra = ra / f"{b['ten']}.mp4"
    with tempfile.TemporaryDirectory() as tam:
        tam = Path(tam)
        nen_toi(tam / "nen.png")
        (tam / "loc.txt").write_text(";\n".join(loc), encoding="utf-8")
        lenh = [FF, "-hide_banner", "-y", *vao, "-i", tam / "nen.png",
                "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", FPS, "-i", "pipe:0",
                "-/filter_complex", tam / "loc.txt", "-map", "[g2]",
                *(["-map", "[am2]", "-c:a", "aac", "-b:a", "192k"] if am else []),
                "-c:v", "libx264", "-crf", 18, "-preset", "medium", "-colorspace", "bt709",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-t", f"{moc:.3f}",
                "-movflags", "+faststart", f_ra]
        with open(tam / "loi.txt", "wb") as nk:
            pr = subprocess.Popen([str(c) for c in lenh], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=nk)
            try:
                for i in range(round(moc * FPS)):
                    pr.stdin.write(lop.khung(i / FPS))
                pr.stdin.close()
            except OSError:     # ffmpeg dừng giữa chừng, lỗi thật nằm trong nhật ký
                pass
            pr.wait()
        if pr.returncode:
            loi("ffmpeg báo:\n" + (tam / "loi.txt").read_text(encoding="utf-8", errors="replace")[-1800:])
    that = thong_tin(f_ra)["dai"]
    if abs(that - moc) > 0.3:
        loi(f"{f_ra.name} dài {that}s, kế hoạch là {moc:.1f}s")
    anh_luoi(f_ra, that, ra / f"{b['ten']}-xem.jpg")
    print(f"XONG {f_ra}  {that:.1f}s", flush=True)


def dung(a):
    f = Path(a.ke_hoach).expanduser().resolve()
    kh = json.loads(f.read_text(encoding="utf-8-sig"))
    video = Path(kh["video"]).expanduser()
    video = video if video.is_absolute() else f.parent / video
    tt = thong_tin(video)
    f_pd = f.parent / "phu-de.json"
    phu_de = json.loads(f_pd.read_text(encoding="utf-8-sig")) if f_pd.exists() else []
    f_tu = f.parent / "tung-tu.json"
    tung_tu = json.loads(f_tu.read_text(encoding="utf-8")) if f_tu.exists() else []
    kiem(kh, phu_de, tt["dai"])
    chon = [b for b in kh["ban"] if not a.chi or b["ten"] == a.chi]
    if not chon:
        loi(f"không có bản tên {a.chi}")
    for b in chon:
        dung_ban(b, video, tt, phu_de, tung_tu, f.parent)


p = argparse.ArgumentParser()
c = p.add_subparsers(required=True)
q = c.add_parser("phan-tich")
q.add_argument("video")
q.add_argument("--ra")
q.add_argument("--model", default="large-v3-turbo")
q.add_argument("--ngon-ngu", default="vi")
q.add_argument("--lam-lai", action="store_true")
q.set_defaults(f=phan_tich)
q = c.add_parser("dung")
q.add_argument("ke_hoach")
q.add_argument("--chi")
q.set_defaults(f=dung)
a = p.parse_args()
a.f(a)
