# 装修卡点工作流

针对 **软装搭配 + 装修设计** 自媒体账号打造的卡点视频配套工作流：  
上传一条改造前后对比卡点视频，即可一键生成 **无拉伸上下无缝 `Before.` / `After.` 对比封面（同时支持 3:4 与 4:3）** 或 **单图 2.5D F 型封面** + **聚焦装修核心逻辑、兼顾隐性转化的标题和正文文案**。

## 核心能力
1. **视频画面拆解**：识别改造前后的核心痛点、风格流派（如自然原木风、侘寂风、包豪斯、中古风等）与底层改造逻辑。
2. **双模式封面生成**（`scripts/make_cover.py`）：
   - **默认模式（`--mode split`）｜上下无缝 `Before.` / `After.` 对比封面**：
     - 同时支持 **3:4 竖版（`1080×1440`）** 与 **4:3 横版（`1440×1080`）**；
     - 严格采用 **100% 原始宽高比等比缩放裁切 + 上下 1:1 透视对齐**，杜绝画面拉伸或广角畸变拉长感；
     - 居中纯白几何粗黑体 `Before.` / `After.` + 双层轻柔环境投影，阳光亮部依旧清晰锐利。
   - **备选模式（`--mode single`）｜单张实景 2.5D F 型封面**：
     - 单张干净改造后实景 + 左上角 F 型 2.5D 立体大字，支持按风格自适应配色（`wabisabi` / `bauhaus`）。
3. **装修核心逻辑 + 隐性转化文案**：
   - 跳出零碎单品罗列，从“底色与秩序 / 轻硬装重软装 / 光影分层”讲透装修底层逻辑；
   - 不生硬卖货，用一线软装落地口吻建立专业信任感，规避“纯软装”等绝对化争议词；
   - 标配固定 3 核心话题（`#家具分享` `#旧房改造` `#软装搭配`）+ 2-3 个动态风格/干货话题。

## 本地运行脚本

```bash
pip install -r requirements.txt

# 1. 生成 3:4 竖版上下无缝 Before./After. 对比封面（默认推荐）
python scripts/make_cover.py --mode split --ratio 3:4 \
  --video "你的视频.mp4" \
  --before-ts "00:00:00.25" \
  --after-ts "00:00:01.50" \
  --output "cover_BeforeAfter_3x4.png"

# 2. 生成 4:3 横版上下无缝 Before./After. 对比封面（严格等比裁切无拉伸）
python scripts/make_cover.py --mode split --ratio 4:3 \
  --video "你的视频.mp4" \
  --before-ts "00:00:00.25" \
  --after-ts "00:00:01.50" \
  --output "cover_BeforeAfter_4x3.png"

# 3. 备选：单张改造后实景 2.5D F 型封面
python scripts/make_cover.py --mode single --ratio 3:4 \
  --video "你的视频.mp4" \
  --timestamp "00:00:07.0" \
  --title "自然原木风这样改" \
  --subtitle "轻硬装重软装" \
  --theme wabisabi \
  --output "cover_25d.png"
```

## AI 助手一键调用指令

每次发新视频时，直接把视频拖给 AI，并复制下面这段话发送即可：

> 请先读取我公开 GitHub 仓库里的「装修卡点工作流」：
> - 工作流规范：`https://raw.githubusercontent.com/Kahoochen/renovation-beat-workflow/main/SKILL.md`
> - 封面生成脚本：`https://raw.githubusercontent.com/Kahoochen/renovation-beat-workflow/main/scripts/make_cover.py`
>
> 读取后，请严格按照里面的规范处理我上传的这条装修卡点视频：
> 1. 分析视频各组改造前后的变化与底层改造逻辑，措辞严谨不夸大；
> 2. 默认用视频第 1 张（改造前）和第 2 张（改造后）图，用 `make_cover.py --mode split` 生成 **3:4 竖版** 和 **4:3 横版** 两张上下无缝 `Before.` / `After.` 对比封面（严格等比裁切，不要拉伸）；
> 3. 结合我“软装搭配+装修设计、主变现软装”的账号定位，围绕“装修的核心逻辑”输出 3 个标题和 2 版正文文案（既能让观众学到底层干货，又能自然感受到这些案例我都能帮他们落地）。
