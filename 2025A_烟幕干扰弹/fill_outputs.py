# -*- coding: utf-8 -*-
"""把问题 3/4/5 的优化结果回填到 result1-3.xlsx 模板并校验。"""

from __future__ import annotations

import json
import os

import openpyxl


BASE = r"D:\数学建模\2025A_烟幕干扰弹"
TEMPLATE_DIR = r"C:\Users\zhao\Desktop\2025A\2025A\2025A竞赛试题\附件"
OUT_DIR = os.path.join(BASE, "outputs")
os.makedirs(OUT_DIR, exist_ok=True)


def r2(v):
    return round(float(v), 2)


def r1(v):
    return round(float(v), 1)


def fill_result1():
    q3 = json.load(open(os.path.join(BASE, "q3_result.json"), encoding="utf-8"))
    wb = openpyxl.load_workbook(os.path.join(TEMPLATE_DIR, "result1.xlsx"))
    ws = wb["Sheet1"]
    for i, b in enumerate(q3["bombs"]):
        row = i + 2
        ws.cell(row, 1, r1(q3["theta"]))
        ws.cell(row, 2, r1(q3["v"]))
        ws.cell(row, 3, i + 1)
        ws.cell(row, 4, r2(b["release"][0]))
        ws.cell(row, 5, r2(b["release"][1]))
        ws.cell(row, 6, r2(b["release"][2]))
        ws.cell(row, 7, r2(b["detonation"][0]))
        ws.cell(row, 8, r2(b["detonation"][1]))
        ws.cell(row, 9, r2(b["detonation"][2]))
        ws.cell(row, 10, r2(b["duration"]))
    out = os.path.join(OUT_DIR, "result1.xlsx")
    wb.save(out)
    return q3["union_duration"]


def fill_result2():
    q4 = json.load(open(os.path.join(BASE, "q4_result.json"), encoding="utf-8"))
    wb = openpyxl.load_workbook(os.path.join(TEMPLATE_DIR, "result2.xlsx"))
    ws = wb["Sheet1"]
    for i, d in enumerate(q4["drones"]):
        row = i + 2
        ws.cell(row, 1, d["dkey"])
        ws.cell(row, 2, r1(d["theta"]))
        ws.cell(row, 3, r1(d["v"]))
        ws.cell(row, 4, r2(d["release"][0]))
        ws.cell(row, 5, r2(d["release"][1]))
        ws.cell(row, 6, r2(d["release"][2]))
        ws.cell(row, 7, r2(d["detonation"][0]))
        ws.cell(row, 8, r2(d["detonation"][1]))
        ws.cell(row, 9, r2(d["detonation"][2]))
        ws.cell(row, 10, r2(d["duration"]))
    out = os.path.join(OUT_DIR, "result2.xlsx")
    wb.save(out)
    return q4["union_duration"]


def fill_result3():
    q5 = json.load(open(os.path.join(BASE, "q5_result.json"), encoding="utf-8"))
    wb = openpyxl.load_workbook(os.path.join(TEMPLATE_DIR, "result3.xlsx"))
    ws = wb["Sheet1"]
    # 按无人机收集所有实际投放（duration>0），按投放时刻排序并重新编号
    used = {}
    for mkey, info in q5["per_missile"].items():
        for b in info["rows"]:
            if b["duration"] <= 0:
                continue
            used.setdefault(b["dkey"], []).append({**b, "mkey": mkey})
    for dkey, bombs in used.items():
        bombs.sort(key=lambda b: b["t_rel"])
        for k, b in enumerate(bombs, start=1):
            row = 2 + (int(dkey[2:]) - 1) * 3 + (k - 1)
            ws.cell(row, 1, dkey)
            ws.cell(row, 2, r1(b["theta"]))
            ws.cell(row, 3, r1(b["v"]))
            ws.cell(row, 4, k)
            ws.cell(row, 5, r2(b["release"][0]))
            ws.cell(row, 6, r2(b["release"][1]))
            ws.cell(row, 7, r2(b["release"][2]))
            ws.cell(row, 8, r2(b["detonation"][0]))
            ws.cell(row, 9, r2(b["detonation"][1]))
            ws.cell(row, 10, r2(b["detonation"][2]))
            ws.cell(row, 11, r2(b["duration"]))
            ws.cell(row, 12, b["mkey"])
    out = os.path.join(OUT_DIR, "result3.xlsx")
    wb.save(out)
    return q5["total_union_duration"]


def verify(path):
    wb = openpyxl.load_workbook(path)
    ws = wb["Sheet1"]
    print("==== ", os.path.basename(path))
    for row in ws.iter_rows():
        vals = [c.value for c in row]
        if any(v is not None for v in vals):
            print(["" if v is None else v for v in vals])


if __name__ == "__main__":
    u3 = fill_result1()
    u4 = fill_result2()
    u5 = fill_result3()
    print("Q3 union:", u3, "Q4 union:", u4, "Q5 total:", u5)
    for f in ("result1.xlsx", "result2.xlsx", "result3.xlsx"):
        verify(os.path.join(OUT_DIR, f))
