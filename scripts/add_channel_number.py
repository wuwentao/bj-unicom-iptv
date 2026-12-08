#!/usr/bin/env python3
"""add_channel_number.py — 为 bj-unicom-iptv.m3u 的每条 #EXTINF 补写 channel-number 属性。

channel-number = IPTV 遥控器频道编号，取自显示名里的纯数字方括号 `[N]`
（例：`CCTV-1综合[1][高清][1080i]` → `channel-number="1"`），即 channels.md §5.2 的「编号」列。
它是独立于 tvg-id（EPG 频道 ID）的字段，属性顺序固定写在 tvg-id **之前**：

    #EXTINF:-1 channel-number="1" tvg-id="1" tvg-name="CCTV1" ... ,CCTV-1综合[1][高清][1080i]

规则：
- 显示名含纯数字 `[N]` → 在第一个 tvg-id= 之前插入 `channel-number="N" `。
- 显示名无纯数字 `[N]`（如 朝阳融媒 / 求索纪录4K / CCTV16奥林匹克4K源1 等）→ **忽略该字段**，不写空值。
- 画质后缀 `[高清]`/`[1080i]`/`[1080p]`/`[4K SDR]`/`[4K HDR]`/`[标清]` 非纯数字，不会被误取。
- **幂等**：已存在的 channel-number 会先剔除再按显示名重算，可反复运行。

只改 #EXTINF 行的属性区，绝不触碰 rtp:// 地址、显示名、排序或成对结构。

用法：
    python3 scripts/add_channel_number.py [m3u文件，默认 bj-unicom-iptv.m3u]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 仓库根（脚本在 scripts/ 下）
DEFAULT_M3U = os.path.join(ROOT, "bj-unicom-iptv.m3u")

# 已有 channel-number 属性（含其后空白），用于幂等剔除后重算
_EXISTING = re.compile(r'channel-number="[^"]*"\s*')
# 显示名里的纯数字方括号 [N]
_NUM = re.compile(r"\[(\d+)\]")


def channel_number(disp):
    """从显示名取 IPTV 编号；无纯数字 [N] 返回 None。"""
    nums = _NUM.findall(disp)
    return nums[-1] if nums else None


def process_extinf(line):
    """给单条 #EXTINF 行补/更新 channel-number，返回 (新行, 是否有编号)。"""
    attrs, sep, disp = line.rpartition(",")  # 显示名 = 最后一个逗号之后（与仓库约定一致）
    if not sep:  # 理论上不该发生；无逗号则原样返回
        return line, False
    attrs = _EXISTING.sub("", attrs)  # 幂等：先清掉旧的 channel-number
    num = channel_number(disp)
    if num is not None:
        m = re.search(r"tvg-id=", attrs)
        if m:
            attrs = attrs[:m.start()] + f'channel-number="{num}" ' + attrs[m.start():]
        else:  # 没有 tvg-id 的异常行：追加到属性末尾
            attrs = attrs.rstrip() + f' channel-number="{num}"'
    return attrs + sep + disp, num is not None


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_M3U
    raw = open(path, encoding="utf-8").read()
    lines = raw.split("\n")  # 保留末尾换行状态（末行若为 "" 会在 join 时还原）

    added, omitted = 0, []
    for i, line in enumerate(lines):
        if line.startswith("#EXTINF"):
            new, has_num = process_extinf(line)
            lines[i] = new
            if has_num:
                added += 1
            else:
                omitted.append(line.rpartition(",")[2])

    open(path, "w", encoding="utf-8").write("\n".join(lines))

    print(f"channel-number 已写入 {added} 个频道；无编号忽略 {len(omitted)} 个：")
    for name in omitted:
        print(f"  - {name}")


if __name__ == "__main__":
    main()
