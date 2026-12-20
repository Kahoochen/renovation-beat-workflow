import argparse
import os
import subprocess
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

RATIO_SIZES = {
    "3:4": (1080, 1440),  # 竖版高点击封面（小红书 / 抖音竖屏）
    "4:3": (1440, 1080),  # 横版高点击封面（视频号 / 抖音横版 / B站）
}


def extract_frame(video_path: str, timestamp: str, out_png: str) -> None:
    cmd = [
        "ffmpeg", "-y",
        "-ss", timestamp,
        "-i", video_path,
        "-frames:v", "1",
        out_png,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def crop_proportional(
    img: Image.Image,
    target_w: int,
    target_h: int,
    x_ratio: float = 0.5,
    y_ratio: float = 0.5,
) -> Image.Image:
    """严格等比缩放并裁切至目标尺寸，绝不做非等比拉伸变形。"""
    iw, ih = img.size
    scale = max(target_w / iw, target_h / ih)
    nw = max(target_w, round(iw * scale))
    nh = max(target_h, round(ih * scale))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)

    max_left = max(0, nw - target_w)
    max_top = max(0, nh - target_h)
    left = int(round(max_left * min(max(x_ratio, 0.0), 1.0)))
    top = int(round(max_top * min(max(y_ratio, 0.0), 1.0)))
    return resized.crop((left, top, left + target_w, top + target_h))


def load_cjk_font(size: int, font_path: str | None = None) -> ImageFont.FreeTypeFont:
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


def load_latin_heavy_font(size: int, font_path: str | None = None) -> ImageFont.FreeTypeFont:
    candidates = []
    if font_path:
        candidates.append(font_path)
    candidates.extend([
        r"C:\Windows\Fonts\seguibl.ttf",   # Segoe UI Black（几何粗黑体，圆点句号）
        r"C:\Windows\Fonts\ariblk.ttf",    # Arial Black
        "/System/Library/Fonts/Supplemental/Arial Black.ttf",
        "/Library/Fonts/Montserrat-Black.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        r"C:\Windows\Fonts\msyhbd.ttc",
    ])
    for path in candidates:
        if path and os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_centered_split_label(
    base_img: Image.Image,
    text: str,
    center_x: int,
    center_y: int,
    font: ImageFont.FreeTypeFont,
) -> Image.Image:
    """绘制极简纯白粗体居中标签 + 双层轻柔环境投影，兼顾阳光亮部清晰度。"""
    dummy = ImageDraw.Draw(base_img)
    bbox = dummy.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = center_x - tw // 2 - bbox[0]
    y = center_y - th // 2 - bbox[1]

    # 外扩柔光投影
    sh1 = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh1).text((x, y + 3), text, font=font, fill=(0, 0, 0, 115))
    sh1 = sh1.filter(ImageFilter.GaussianBlur(radius=16))
    base_img = Image.alpha_composite(base_img, sh1)

    # 内收清晰轮廓投影
    sh2 = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh2).text((x, y + 2), text, font=font, fill=(0, 0, 0, 75))
    sh2 = sh2.filter(ImageFilter.GaussianBlur(radius=5))
    base_img = Image.alpha_composite(base_img, sh2)

    fg = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
    ImageDraw.Draw(fg).text((x, y), text, font=font, fill=(255, 255, 255, 255))
    return Image.alpha_composite(base_img, fg)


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


def generate_split_cover(
    before_path: str,
    after_path: str,
    output_path: str,
    ratio: str = "3:4",
    before_label: str = "Before.",
    after_label: str = "After.",
    font_path: str | None = None,
    y_ratio: float | None = None,
) -> None:
    """
    生成上下无缝 Before. / After. 对比封面（支持 3:4 与 4:3）。
    上下两半采用完全相同的等比缩放与纵深裁切窗口，1:1 透视对齐、绝不拉伸变形。
    """
    w, h = RATIO_SIZES[ratio]
    half_h = h // 2

    # 默认裁切位置：避开顶部/底部超广角畸变区，居中突出餐桌/沙发/灯光核心景深
    if y_ratio is None:
        y_ratio = 0.52 if ratio == "3:4" else 0.45

    before_img = Image.open(before_path).convert("RGB")
    after_img = Image.open(after_path).convert("RGB")
    after_img = ImageEnhance.Contrast(after_img).enhance(1.05)
    after_img = ImageEnhance.Color(after_img).enhance(1.05)

    top_crop = crop_proportional(before_img, w, half_h, x_ratio=0.5, y_ratio=y_ratio).convert("RGBA")
    bot_crop = crop_proportional(after_img, w, half_h, x_ratio=0.5, y_ratio=y_ratio).convert("RGBA")

    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    canvas.paste(top_crop, (0, 0))
    canvas.paste(bot_crop, (0, half_h))

    font_size = 108 if ratio == "3:4" else 92
    font = load_latin_heavy_font(font_size, font_path)
    canvas = draw_centered_split_label(canvas, before_label, w // 2, half_h // 2, font)
    canvas = draw_centered_split_label(canvas, after_label, w // 2, half_h + half_h // 2, font)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    canvas.convert("RGB").save(output_path, quality=95)
    print(f"Split cover ({ratio}, {w}x{h}) saved to: {output_path}")


def generate_single_cover(
    image_path: str,
    output_path: str,
    title: str,
    subtitle: str,
    ratio: str = "3:4",
    font_path: str | None = None,
    theme: str = "wabisabi",
    no_bars: bool = False,
) -> None:
    """生成单张改造后实景 + 左上角 F 型 2.5D 立体大字封面。"""
    w, h = RATIO_SIZES[ratio]
    cfg = THEMES.get(theme, THEMES["wabisabi"])
    after = Image.open(image_path).convert("RGB")
    bg = crop_proportional(after, w, h, x_ratio=0.5, y_ratio=0.5)
    bg = ImageEnhance.Contrast(bg).enhance(1.07)
    bg = ImageEnhance.Color(bg).enhance(1.06)
    canvas = bg.convert("RGBA")

    # Top atmospheric gradient scrim
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(scrim)
    scrim_h = int(h * 0.42)
    for y in range(scrim_h):
        t = y / scrim_h
        alpha = int(195 * ((1 - t) ** 1.55))
        sdraw.line([(0, y), (w, y)], fill=(18, 15, 12, alpha))
    canvas = Image.alpha_composite(canvas, scrim)

    left_x = 68
    top_y = 82

    show_bars = cfg["show_bars"] and not no_bars
    if show_bars:
        geo_shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gs_draw = ImageDraw.Draw(geo_shadow)
        blocks = [
            (left_x, top_y, left_x + 54, top_y + 14, (228, 56, 44, 255), (145, 28, 22, 255)),
            (left_x + 66, top_y, left_x + 120, top_y + 14, (255, 208, 48, 255), (175, 130, 15, 255)),
            (left_x + 132, top_y, left_x + 186, top_y + 14, (34, 102, 224, 255), (18, 56, 135, 255)),
        ]
        for x0, y0, x1, y1_b, _, _ in blocks:
            gs_draw.rounded_rectangle([x0 + 4, y0 + 8, x1 + 4, y1_b + 8], radius=4, fill=(0, 0, 0, 150))
        geo_shadow = geo_shadow.filter(ImageFilter.GaussianBlur(radius=8))
        canvas = Image.alpha_composite(canvas, geo_shadow)

        g_draw = ImageDraw.Draw(canvas)
        for x0, y0, x1, y1_b, face_c, side_c in blocks:
            g_draw.rounded_rectangle([x0 + 3, y0 + 4, x1 + 3, y1_b + 4], radius=3, fill=side_c)
            g_draw.rounded_rectangle([x0, y0, x1, y1_b], radius=3, fill=face_c)
        y1 = top_y + 34
    else:
        y1 = top_y

    font_h1 = load_cjk_font(114, font_path)
    font_h2 = load_cjk_font(86, font_path)

    canvas = draw_25d_text(
        canvas,
        left_x,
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
        left_x,
        y2,
        subtitle,
        font_h2,
        face_color=cfg["h2_face"],
        extrude_color=cfg["h2_extrude"],
        depth=7,
        shadow_blur=18,
    )

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    canvas.convert("RGB").save(output_path, quality=95)
    print(f"Single 2.5D cover ({ratio}, {w}x{h}) saved to: {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="生成装修卡点封面：支持上下无缝 Before./After. 对比封面（3:4 & 4:3 无拉伸）与单图 2.5D F 型封面"
    )
    parser.add_argument(
        "--mode",
        choices=["split", "single"],
        default=None,
        help="封面模式：split=上下无缝Before/After对比（推荐），single=单张改造后实景+2.5D F型大字；省略时按输入参数自动识别",
    )
    parser.add_argument(
        "--ratio",
        choices=["3:4", "4:3"],
        default="3:4",
        help="输出画幅比例：3:4 (1080x1440) 或 4:3 (1440x1080)，默认 3:4",
    )

    # 通用视频源
    parser.add_argument("--video", help="卡点视频路径")

    # split 模式参数
    parser.add_argument("--before-image", help="split 模式：改造前实景图路径")
    parser.add_argument("--after-image", help="split 模式：改造后实景图路径")
    parser.add_argument("--before-ts", help="split 模式：视频改造前抽帧时间点（如 00:00:00.25）")
    parser.add_argument("--after-ts", help="split 模式：视频改造后抽帧时间点（如 00:00:01.50）")
    parser.add_argument("--before-label", default="Before.", help="split 模式上半区居中文字，默认 Before.")
    parser.add_argument("--after-label", default="After.", help="split 模式下半区居中文字，默认 After.")
    parser.add_argument(
        "--y-ratio",
        type=float,
        default=None,
        help="split 模式纵深裁切位置（0.0=最顶，1.0=最底），默认 3:4 取 0.52，4:3 取 0.45",
    )

    # single 模式参数（向下兼容旧命令）
    parser.add_argument("--image", help="single 模式：改造后实景图路径")
    parser.add_argument("--timestamp", default="00:00:05.0", help="single 模式：抽帧时间点，默认 00:00:05.0")
    parser.add_argument("--title", default="小户型也有氛围感", help="single 模式第一行主标题")
    parser.add_argument("--subtitle", default="小改动，大变化", help="single 模式第二行副标题")
    parser.add_argument("--theme", default="wabisabi", choices=["wabisabi", "bauhaus"], help="single 模式配色主题")
    parser.add_argument("--no-bars", action="store_true", help="single 模式不显示顶部三原色条")

    parser.add_argument("--output", default="cover.png", help="输出封面路径")
    parser.add_argument("--font", default=None, help="自定义字体路径（可选）")
    args = parser.parse_args()

    # 自动判定模式以保持完全向下兼容
    mode = args.mode
    if mode is None:
        if args.before_image or args.after_image or args.before_ts or args.after_ts:
            mode = "split"
        else:
            mode = "single"

    if mode == "split":
        if args.before_image and args.after_image:
            generate_split_cover(
                args.before_image,
                args.after_image,
                args.output,
                ratio=args.ratio,
                before_label=args.before_label,
                after_label=args.after_label,
                font_path=args.font,
                y_ratio=args.y_ratio,
            )
        elif args.video and args.before_ts and args.after_ts:
            with tempfile.TemporaryDirectory() as tmpdir:
                b_png = os.path.join(tmpdir, "before.png")
                a_png = os.path.join(tmpdir, "after.png")
                extract_frame(args.video, args.before_ts, b_png)
                extract_frame(args.video, args.after_ts, a_png)
                generate_split_cover(
                    b_png,
                    a_png,
                    args.output,
                    ratio=args.ratio,
                    before_label=args.before_label,
                    after_label=args.after_label,
                    font_path=args.font,
                    y_ratio=args.y_ratio,
                )
        else:
            parser.error("split 模式需提供 (--before-image 与 --after-image) 或 (--video 与 --before-ts --after-ts)")
    else:
        if args.video:
            with tempfile.TemporaryDirectory() as tmpdir:
                frame_path = os.path.join(tmpdir, "frame.png")
                extract_frame(args.video, args.timestamp, frame_path)
                generate_single_cover(
                    frame_path,
                    args.output,
                    args.title,
                    args.subtitle,
                    ratio=args.ratio,
                    font_path=args.font,
                    theme=args.theme,
                    no_bars=args.no_bars,
                )
        elif args.image:
            generate_single_cover(
                args.image,
                args.output,
                args.title,
                args.subtitle,
                ratio=args.ratio,
                font_path=args.font,
                theme=args.theme,
                no_bars=args.no_bars,
            )
        else:
            parser.error("single 模式需提供 --image 或 --video")


if __name__ == "__main__":
    main()
