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
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

for luong in (sys.stdout, sys.stderr):
    luong.reconfigure(encoding="utf-8", errors="replace")

FF = imageio_ffmpeg.get_ffmpeg_exe()
FONT = Path(__file__).resolve().parent.parent / "font"
W, H, FPS = 1080, 1920, 30
LE = 120            # chừa 2 bên, tránh cột nút bên phải của TikTok
Y_TIEU_DE = 230     # mép trên của tiêu đề
Y_PHU_DE = 1380     # mép dưới của phụ đề, phía trên vùng mô tả của TikTok
KIEU = {            # chữ tiêu đề, nền tiêu đề, chữ phụ đề
    "trang": ("#111111", "#FFFFFF", "#FFFFFF"),
    "den": ("#FFFFFF", "#111111", "#FFFFFF"),
    "vang": ("#111111", "#FFD84D", "#FFE88A"),
    "do": ("#FFFFFF", "#C8102E", "#FFFFFF"),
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
        dong = chia_dong([(w.start, w.end, w.word.strip()) for d in doan for w in d.words or [] if w.word.strip()])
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


def anh_chu(chu, kieu, loai, ra):
    """Vẽ 1 lớp chữ trong suốt cỡ khung hình (không phụ thuộc bản ffmpeg có drawtext hay không)."""
    mau_td, nen_td, mau_pd = KIEU[kieu]
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    rong = W - 2 * LE
    if loai == "phu-de":
        font = ImageFont.truetype(str(FONT / "BeVietnamPro-Bold.ttf"), 60)
        dong = xuong_dong(chu, font, rong)
        cao = 80
        y = Y_PHU_DE - cao * len(dong)
        for x in dong:
            d.text((W / 2, y + cao / 2), x, font=font, fill=mau_pd, anchor="mm",
                   stroke_width=6, stroke_fill="#000000")
            y += cao
    else:
        co = 74
        while True:
            font = ImageFont.truetype(str(FONT / "BeVietnamPro-Bold.ttf"), co)
            dong = xuong_dong(chu, font, rong - 60)
            if (len(dong) <= 3 and max(map(font.getlength, dong)) <= rong - 60) or co <= 44:
                break
            co -= 4
        cao = int(co * 1.42)
        y = Y_TIEU_DE
        # vẽ hết nền trước để nền dòng dưới không che dấu nặng của dòng trên
        for lop in ("nen", "chu"):
            for i, x in enumerate(dong):
                r = font.getlength(x) / 2 + 30
                y0 = y + i * cao
                if lop == "nen":
                    d.rectangle((W / 2 - r, y0, W / 2 + r, y0 + cao), fill=nen_td)
                else:
                    d.text((W / 2, y0 + cao / 2), x, font=font, fill=mau_td, anchor="mm")
    im.save(ra)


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
        if b.get("kieu", "trang") not in KIEU:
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


def dung_ban(b, video, tt, phu_de, ra):
    toc = b.get("toc_do", 1)
    kieu = b.get("kieu", "trang")
    loc, noi, lop, moc = [], "", [], 0.0
    mau = ("zscale=t=linear:npl=100,format=gbrpf32le,tonemap=hable:desat=0,"
           "zscale=p=bt709:t=bt709:m=bt709:r=tv,") if tt["hdr"] else ""
    vao = []
    for i, d in enumerate(b["doan"]):
        s, e = noi_mep(d, phu_de, tt["dai"])
        z, x, y = d.get("zoom", 1), d.get("x", 0.5), d.get("y", 0.5)
        w2, h2 = round(W * z / 2) * 2, round(H * z / 2) * 2
        dai = (e - s) / toc
        vao += ["-ss", f"{s:.3f}", "-t", f"{e - s:.3f}", "-i", video]
        loc.append(f"[{i}:v:0]{mau}scale={w2}:{h2}:force_original_aspect_ratio=increase,"
                   f"crop={W}:{H}:(iw-ow)*{x}:(ih-oh)*{y},setsar=1,setpts=(PTS-STARTPTS)/{toc},"
                   f"fps={FPS},format=yuv420p[v{i}]")
        if tt["co_tieng"]:
            loc.append(f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,"
                       f"atempo={toc},afade=t=in:d=0.02,afade=t=out:st={max(0, dai - 0.03):.3f}:d=0.03[a{i}]")
        noi += f"[v{i}]" + (f"[a{i}]" if tt["co_tieng"] else "")
        if b.get("phu_de", True):
            for p in phu_de:
                a1, b1 = max(p["tu"], d["tu"]), min(p["den"], d["den"])
                if b1 - a1 > 0.15 and p["chu"].strip():
                    lop.append([moc + (a1 - s) / toc, moc + (b1 - s) / toc, p["chu"], "phu-de"])
        moc += dai
    for i in range(len(lop) - 1):   # giữ dòng tới dòng sau để chữ không nháy
        if 0 < lop[i + 1][0] - lop[i][1] < 0.3:
            lop[i][1] = lop[i + 1][0]
    if b.get("tieu_de"):
        lop.append([0, min(b.get("tieu_de_giay", 3), moc), b["tieu_de"], "tieu-de"])
    if b.get("chu_cuoi"):
        lop.append([max(0, moc - b.get("chu_cuoi_giay", 3)), moc + 1, b["chu_cuoi"], "tieu-de"])

    n = len(b["doan"])
    am = 1 if tt["co_tieng"] else 0
    loc.append(f"{noi}concat=n={n}:v=1:a={am}[g0]" + ("[am]" if am else ""))
    with tempfile.TemporaryDirectory() as tam:
        for k, (t1, t2, chu, loai) in enumerate(lop):
            f = Path(tam) / f"{k}.png"
            anh_chu(chu, kieu, loai, f)
            vao += ["-i", f]
            loc.append(f"[g{k}][{n + k}:v]overlay=0:0:enable='gte(t,{t1:.3f})*lt(t,{t2:.3f})'[g{k + 1}]")
        if am:
            loc.append("[am]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[am2]")
        kich = Path(tam) / "loc.txt"
        kich.write_text(";\n".join(loc), encoding="utf-8")
        f_ra = ra / f"{b['ten']}.mp4"
        ff(*vao, "-/filter_complex", kich, "-map", f"[g{len(lop)}]",
           *(["-map", "[am2]", "-c:a", "aac", "-b:a", "160k"] if am else []),
           "-c:v", "libx264", "-crf", 19, "-preset", "medium", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-t", f"{moc:.3f}", "-movflags", "+faststart", f_ra)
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
    kiem(kh, phu_de, tt["dai"])
    chon = [b for b in kh["ban"] if not a.chi or b["ten"] == a.chi]
    if not chon:
        loi(f"không có bản tên {a.chi}")
    for b in chon:
        dung_ban(b, video, tt, phu_de, f.parent)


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
