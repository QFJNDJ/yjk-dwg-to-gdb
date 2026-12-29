"""只读检查含重复自然层的盈建科转图清单，参数单位为 mm。"""
import argparse
import re
import math
import configparser
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("ini", type=Path)
parser.add_argument("levels", type=int, nargs="+")
parser.add_argument("--eave", type=int, help="檐口相对标高 mm，仅提示差值")
args = parser.parse_args()
try:
    raw = args.ini.read_bytes()
except OSError as exc:
    parser.exit(1, f"请等待转图结束并检查清单路径 {exc}\n")
cfg = configparser.ConfigParser(interpolation=None)
for enc in ("utf-8-sig", "gb18030", "utf-16"):
    try:
        cfg.clear()
        cfg.read_string(raw.decode(enc))
        if "模型信息" in cfg:
            break
    except (UnicodeError, configparser.Error):
        continue
else:
    parser.exit(1, "无法读取模型信息，请核查清单。")
expected = args.levels
if sorted(set(expected)) != expected:
    parser.error("按升序输入不重复的层底标高")
try:
    n = int(cfg["模型信息"]["标准层数"])
    floors = {}
    for i in range(1, n + 1):
        row = cfg[f"第{i}标准层"]
        keys = ("对应自然层号", "对应自然层底标高", "对应自然层层高")
        cols = [re.split(r"[、,，]", row[key]) for key in keys]
        if len({len(col) for col in cols}) != 1:
            raise ValueError(f"标准层 {i} 的层号、底标高和层高数量不一致")
        for number, base, height in zip(*cols):
            number = int(number)
            if number in floors:
                raise ValueError(f"重复自然层号 {number}")
            floors[number] = (row["平面图名"], float(base), float(height))
    print(f"标准层 {n}，自然层 {len(floors)}，预期自然层 {len(expected)}")
    bad = len(floors) != len(expected)
    for i, number in enumerate(sorted(floors)):
        name, z, h = floors[number]
        issues = []
        if not math.isfinite(z) or not math.isfinite(h) or h <= 0:
            issues.append("无效标高或层高")
        if i >= len(expected) or z != expected[i]:
            issues.append("层底与预期不符或超出预期层数")
        if i + 1 < len(expected) and h != expected[i + 1] - expected[i]:
            issues.append("层高与相邻设计标高差不符")
        if i == len(expected) - 1 and args.eave is not None and z + h != args.eave:
            issues.append(f"层顶相对檐口差 {z+h-args.eave:+g} mm，核查坡屋面或局部机房")
        bad |= bool(issues)
        if any(t in name for t in ("屋顶", "屋面", "平台", "机房", "夹层")):
            issues.append("提示：人工确认是否独立自然层")
        print(number, name, f"层底 {z:g} 层高 {h:g} mm", "，".join(issues))
    print("编号规则、末层高度和最终模型仍需在软件中复核。")
    raise SystemExit(int(bad))
except (KeyError, ValueError) as exc:
    parser.exit(1, f"字段缺失或格式不支持，需人工复核 {exc}\n")
