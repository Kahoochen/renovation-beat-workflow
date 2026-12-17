import argparse
import os
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

W, H = 1080, 1440  # 3:4 vertical high-res cover


def extract_frame(video_path: str, timestamp: str, out_png: str) -> None:
    cmd = [
        "ffmpeg", "-y",
        "-ss", timestamp,
        "-i", video_path,
        "-frames:v", "1",
        out_png,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def crop_cover(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    iw, ih = img.size
    scale = max(target_w / iw, target_h / ih)
    nw, nh = int(iw * scale), int(ih * scale)
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - target_w) // 2
    top = (nh - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def load_font(size: int, font_path: str | None = None) -> ImageFont.FreeTypeFont:
    candidates = []
    if font_path:
        candidates.append(font_path)
    candidates.extend([
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\msyh.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    ])
    for path in candidates:
        if path and os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_25d_text(
    base_img: Image.Image,
    x: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    face_color: tuple,
    extrude_color: tuple,
    depth: int = 8,
    shadow_blur: int = 18,
) -> Image.Image:
    # Layer A: Soft floating ambient occlusion shadow
    shadow_layer = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    sh_draw = ImageDraw.Draw(shadow_layer)
    sh_draw.text((x + depth + 6, y + depth + 12), text, font=font, fill=(0, 0, 0, 185))
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    base_img = Image.alpha_composite(base_img, shadow_layer)

    # Layer B: Crisp 2.5D diagonal extrusion thickness
    ext_layer = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    ex_draw = ImageDraw.Draw(ext_layer)
    for step in range(depth, 0, -1):
        factor = 0.72 + 0.28 * (1 - step / depth)
        c = (
            int(extrude_color[0] * factor),
            int(extrude_color[1] * factor),
            int(extrude_color[2] * factor),
            255,
        )
        ex_draw.text((x + step, y + step), text, font=font, fill=c)
    base_img = Image.alpha_composite(base_img, ext_layer)

    # Layer C: Subtle top-left rim highlight + crisp front face
    face_layer = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    f_draw = ImageDraw.Draw(face_layer)
    f_draw.text((x - 1, y - 1), text, font=font, fill=(255, 255, 255, 160))
    f_draw.text((x, y), text, font=font, fill=face_color)
    return Image.alpha_composite(base_img, face_layer)


THEMES = {
    "bauhaus": {
        "show_bars": True,
        "h1_face": (255, 255, 255, 255),
        "h1_extrude": (150, 162, 180, 255),
        "h2_face": (255, 214, 64, 255),
        "h2_extrude": (176, 118, 12, 255),
    },
    "wabisabi": {
        "show_bars": False,
        "h1_face": (250, 245, 236, 255),     # Warm linen off-white
        "h1_extrude": (158, 145, 128, 255),  # Warm microcement taupe
        "h2_face": (232, 192, 138, 255),     # Warm sand / raw oak gold
        "h2_extrude": (136, 96, 56, 255),    # Deep raw walnut brown
    },
}


def generate_cover(
    image_path: str,
    output_path: str,
    title: str,
    subtitle: str,
    font_path: str | None = None,
    theme: str = "wabisabi",
    no_bars: bool = False,
) -> None:
    cfg = THEMES.get(theme, THEMES["wabisabi"])
    after = Image.open(image_path).convert("RGB")
    bg = crop_cover(after, W, H)
    bg = ImageEnhance.Contrast(bg).enhance(1.07)
    bg = ImageEnhance.Color(bg).enhance(1.06)
    canvas = bg.convert("RGBA")

    # Top atmospheric gradient scrim
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(scrim)
    scrim_h = int(H * 0.42)
    for y in range(scrim_h):
        t = y / scrim_h
        alpha = int(195 * ((1 - t) ** 1.55))
        sdraw.line([(0, y), (W, y)], fill=(18, 15, 12, alpha))
    canvas = Image.alpha_composite(canvas, scrim)

    LEFT_X = 68
    TOP_Y = 82

    show_bars = cfg["show_bars"] and not no_bars
    if show_bars:
        geo_shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gs_draw = ImageDraw.Draw(geo_shadow)
        blocks = [
            (LEFT_X, TOP_Y, LEFT_X + 54, TOP_Y + 14, (228, 56, 44, 255), (145, 28, 22, 255)),
            (LEFT_X + 66, TOP_Y, LEFT_X + 120, TOP_Y + 14, (255, 208, 48, 255), (175, 130, 15, 255)),
            (LEFT_X + 132, TOP_Y, LEFT_X + 186, TOP_Y + 14, (34, 102, 224, 255), (18, 56, 135, 255)),
        ]
        for x0, y0, x1, y1, _, _ in blocks:
            gs_draw.rounded_rectangle([x0 + 4, y0 + 8, x1 + 4, y1 + 8], radius=4, fill=(0, 0, 0, 150))
        geo_shadow = geo_shadow.filter(ImageFilter.GaussianBlur(radius=8))
        canvas = Image.alpha_composite(canvas, geo_shadow)

        g_draw = ImageDraw.Draw(canvas)
        for x0, y0, x1, y1, face_c, side_c in blocks:
            g_draw.rounded_rectangle([x0 + 3, y0 + 4, x1 + 3, y1 + 4], radius=3, fill=side_c)
            g_draw.rounded_rectangle([x0, y0, x1, y1], radius=3, fill=face_c)
        y1 = TOP_Y + 34
    else:
        y1 = TOP_Y

    font_h1 = load_font(114, font_path)
    font_h2 = load_font(86, font_path)

    canvas = draw_25d_text(
        canvas,
        LEFT_X,
        y1,
        title,
        font_h1,
        face_color=cfg["h1_face"],
        extrude_color=cfg["h1_extrude"],
        depth=8,
        shadow_blur=20,
    )

    y2 = y1 + 142
    canvas = draw_25d_text(
        canvas,
        LEFT_X,
        y2,
        subtitle,
        font_h2,
        face_color=cfg["h2_face"],
        extrude_color=cfg["h2_extrude"],
        depth=7,
        shadow_blur=18,
    )

    canvas.convert("RGB").save(output_path, quality=95)
    print(f"Cover saved to: {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="生成 3:4 竖版 2.5D F型装修卡点封面")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--image", help="改造后实景图路径")
    src.add_argument("--video", help="卡点视频路径（配合 --timestamp 抽帧）")
    parser.add_argument("--timestamp", default="00:00:05.0", help="抽帧时间点，默认 00:00:05.0")
    parser.add_argument("--title", default="小户型也有氛围感", help="第一行主标题")
    parser.add_argument("--subtitle", default="小改动，大变化", help="第二行副标题")
    parser.add_argument("--output", default="cover_25d.png", help="输出封面路径")
    parser.add_argument("--font", default=None, help="自定义中文字体路径（可选）")
    parser.add_argument("--theme", default="wabisabi", choices=["wabisabi", "bauhaus"], help="配色主题")
    parser.add_argument("--no-bars", action="store_true", help="不显示顶部三原色条")
    args = parser.parse_args()

    if args.video:
        with tempfile.TemporaryDirectory() as tmpdir:
            frame_path = os.path.join(tmpdir, "frame.png")
            extract_frame(args.video, args.timestamp, frame_path)
            generate_cover(frame_path, args.output, args.title, args.subtitle, args.font, args.theme, args.no_bars)
    else:
        generate_cover(args.image, args.output, args.title, args.subtitle, args.font, args.theme, args.no_bars)


if __name__ == "__main__":
    main()
