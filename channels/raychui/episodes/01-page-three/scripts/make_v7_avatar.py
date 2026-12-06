"""v7（主编对 v6 的意见，605.07 秒）：P41 Sam Altman 的 X 头像，做成圆形纸贴纸，贴在 L 站博客题头卡（L-altman-title）右侧空白处。

    cd channels/raychui/zig && uv run --project . --locked python -B ../episodes/01-page-three/scripts/make_v7_avatar.py $RAYCHUI_MEDIA_ROOT <头像原图 jpg>

头像原图：X 账号 @sama 当前头像，取自 X 公开图床（不登录）：
https://pbs.twimg.com/profile_images/2046764873200394240/r7BxVezs_400x400.jpg（400×400，2026-12-06 下载，
SHA-256 0bc416b53db7d0c6d572ac5ca8043e285420fae428f4cf644f9a7f9045e7c58b；地址由 api.fxtwitter.com/sama 的公开资料查到，
与 unavatar.io/x/sama 返回的图逐字节相同）。原图另存一份到 sources/src/。

输出（sources/ 下，按 2 倍存，显示约 170 画布像素宽）：
- altman-x-avatar.png         圆形头像 + 白色模切边 + 细墨线，下方一小条手写 “@sama on X” 纸条
- altman-x-avatar-shadow.png  投影，同其他卡的阴影做法（放大一圈、模糊、半透明）
"""
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

M, SRC = Path(sys.argv[1]), Path(sys.argv[2])
OUT = M / "episodes/01-page-three/assets/full/sources"
(OUT / "src").mkdir(exist_ok=True)
shutil.copyfile(SRC, OUT / "src" / "sama-x-avatar-400.jpg")

K = 2                      # 存图倍数
D = 150 * K                # 头像直径
B = 9 * K                  # 白边
INK = (38, 34, 30, 255)
PAPER = (253, 250, 243, 255)
W = D + 2 * B + 8 * K
H = W + 46 * K
img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
cx, cy = W // 2, W // 2
d = ImageDraw.Draw(img)
# 白色模切边 + 细墨线（略微不正圆，手作感）
d.ellipse((cx - D // 2 - B, cy - D // 2 - B, cx + D // 2 + B, cy + D // 2 + B - K), fill=PAPER, outline=INK, width=2 * K)
# 圆形头像（X 也是整张方图裁圆）
av = Image.open(SRC).convert("RGB").resize((D, D), Image.LANCZOS)
mask = Image.new("L", (D, D), 0); ImageDraw.Draw(mask).ellipse((0, 0, D - 1, D - 1), fill=255)
img.paste(av, (cx - D // 2, cy - D // 2), mask)
d.ellipse((cx - D // 2, cy - D // 2, cx + D // 2, cy + D // 2), outline=(60, 54, 48, 255), width=K)
# 下方手写纸条 “@sama on X”
font = ImageFont.truetype(str(M / "stage/fonts/Kalam-Bold.ttf"), 22 * K)
text = "@sama on X"
tw = d.textlength(text, font=font)
lx0, ly0 = cx - tw / 2 - 10 * K, W - 10 * K
d.rectangle((lx0, ly0, cx + tw / 2 + 10 * K, ly0 + 34 * K), fill=(246, 236, 204, 255))
d.text((cx, ly0 + 17 * K), text, font=font, fill=INK, anchor="mm")
img.save(OUT / "altman-x-avatar.png")
# 投影：外扩 8%，高斯模糊，黑色 30%
pad = int(W * .04)
sh = Image.new("RGBA", (W + 2 * pad, H + 2 * pad), (0, 0, 0, 0))
a = img.getchannel("A").point(lambda v: 255 if v > 0 else 0)
sh.paste((0, 0, 0, 255), (pad, pad), a)
alpha = sh.getchannel("A").filter(ImageFilter.GaussianBlur(6 * K)).point(lambda v: int(v * .30))
sh = Image.new("RGBA", sh.size, (0, 0, 0, 0)); sh.putalpha(alpha)
sh.save(OUT / "altman-x-avatar-shadow.png")
print(img.size, sh.size, pad)
