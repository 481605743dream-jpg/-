# -*- coding: utf-8 -*-
"""生成正式论文格式的 Word 文档（2025A 烟幕干扰弹投放策略）。"""

from __future__ import annotations

import json
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt


BASE = r"D:\数学建模\2025A_烟幕干扰弹"
OUT = os.path.join(BASE, "2025A_烟幕干扰弹论文.docx")


def load(name):
    return json.load(open(os.path.join(BASE, name), encoding="utf-8"))


def set_fonts(doc):
    style = doc.styles["Normal"]
    style.font.name = "SimSun"
    style.font.size = Pt(12)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")


def add_table(doc, header, rows):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    for j, h in enumerate(header):
        t.rows[0].cells[j].text = str(h)
    for r in rows:
        cells = t.add_row().cells
        for j, v in enumerate(r):
            cells[j].text = str(v)
    return t


def main():
    q1 = load("q1_result.json")
    q2 = load("q2_result.json")
    q3 = load("q3_result.json")
    q4 = load("q4_result.json")
    q5 = load("q5_result.json")

    doc = Document()
    set_fonts(doc)

    title = doc.add_heading("烟幕干扰弹投放策略的建模与优化", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("摘要：针对多无人机烟幕干扰弹对多枚来袭导弹的遮蔽问题，"
                      "本文以“导弹-真目标视线线段与半径 10 m 云团球相交”为有效遮蔽判据，"
                      "建立无人机匀速直线飞行、烟幕弹自由落体、云团匀速下沉的运动学模型，"
                      "并将投放策略问题转化为以有效遮蔽时长并集最大为目标的参数优化问题。"
                      "采用“精细时间网格仿真 + 差分进化 + 局部细化”求解；问题 5 进一步采用"
                      "“无人机-导弹能力矩阵 + 小规模分配枚举 + 分组多弹优化”两阶段策略。"
                      "求解得到问题 1~5 的有效遮蔽时长分别为 1.44 s、4.84 s、5.80 s、"
                      "13.98 s 和 23.76 s，并给出每枚烟幕弹的投放点、起爆点及对应导弹。")
    doc.add_paragraph("关键词：烟幕干扰弹；视线遮蔽；运动学仿真；差分进化；投放策略")

    doc.add_heading("1 问题重述", level=1)
    doc.add_paragraph("烟幕干扰弹在目标前方空域起爆形成球状烟幕云团，云团半径 10 m，"
                      "起爆后以 3 m/s 匀速下沉，起爆后 20 s 内对真目标有效遮蔽。"
                      "来袭空地导弹以 300 m/s 直指假目标（原点），真目标为底面圆心 (0,200,0)、"
                      "半径 7 m、高 10 m 的圆柱。警戒雷达发现 M1、M2、M3 三枚导弹与 FY1~FY5 五架"
                      "无人机的位置后，无人机可瞬时调整航向并以 70~140 m/s 等高度匀速直线飞行，"
                      "同一无人机相邻两次投放间隔至少 1 s。需要设计航向、速度、投放点与起爆点，"
                      "使真目标的有效遮蔽时间尽可能长。")

    doc.add_heading("2 模型假设", level=1)
    for h in [
        "（1）有效遮蔽判据：导弹与真目标中心 (0,200,5) 的视线线段与云团球相交，即云团中心到线段的距离不超过 10 m；",
        "（2）烟幕弹脱离无人机后水平速度继承无人机，竖直初速为 0，仅受重力 g=9.8 m/s²，忽略空气阻力；",
        "（3）云团起爆后瞬时成球，中心水平位置不变，以 3 m/s 匀速下沉，有效期为起爆后 20 s；",
        "（4）同一无人机的所有弹共用航向与速度，投放后航向与速度不再调整；",
        "（5）导弹速度恒为 300 m/s，方向始终指向假目标（原点）。",
    ]:
        doc.add_paragraph(h)

    doc.add_heading("3 符号说明", level=1)
    add_table(doc, ["符号", "含义", "单位"], [
        ["θ_i", "无人机 i 航向角（x 轴正向逆时针为正）", "度"],
        ["v_i", "无人机 i 飞行速度", "m/s"],
        ["t_ik", "第 i 机第 k 弹投放时刻", "s"],
        ["τ_ik", "第 k 弹引信延时", "s"],
        ["R_ik, D_ik", "投放点与起爆点坐标", "m"],
        ["C_ik(t)", "云团中心坐标", "m"],
        ["P_j(t)", "导弹 j 坐标", "m"],
        ["T", "真目标中心参考点 (0,200,5)", "m"],
        ["d_ikj(t)", "云团中心到视线线段距离", "m"],
        ["U", "有效遮蔽总时长", "s"],
    ])

    doc.add_heading("4 模型建立", level=1)
    doc.add_heading("4.1 运动学模型", level=2)
    doc.add_paragraph("无人机 i 的航向单位向量：u_i = (cos θ_i, sin θ_i, 0)。")
    doc.add_paragraph("投放点：R_ik = P_i0 + v_i × t_ik × u_i。")
    doc.add_paragraph("起爆点：D_ik = R_ik + v_i × τ_ik × u_i - (0, 0, 0.5 × g × τ_ik²)。")
    doc.add_paragraph("云团中心：C_ik(t) = D_ik + (0, 0, -3) × (t - t_ikD)，t ∈ [t_ikD, t_ikD+20]。")
    doc.add_paragraph("导弹位置：P_j(t) = P_j0 - 300 × t × (P_j0 / |P_j0|)。")

    doc.add_heading("4.2 有效遮蔽判据", level=2)
    doc.add_paragraph("t 时刻第 k 弹对导弹 j 有效，当且仅当云团中心到线段 [P_j(t), T] 的"
                      "距离 d_ikj(t) ≤ 10 m，且 t 处于该弹起爆后的 20 s 窗口内。")

    doc.add_heading("4.3 目标函数与约束", level=2)
    doc.add_paragraph("问题 1~4 的目标为单导弹遮蔽并集时长最大："
                      "U = 所有弹的 { t : d(t) ≤ 10，t 在对应 20 s 窗口内 } 并集的时间长度。")
    doc.add_paragraph("问题 5 的目标为三枚导弹各自并集时长之和最大。")
    doc.add_paragraph("约束：70 ≤ v_i ≤ 140 m/s；0 ≤ θ_i < 360°；t_ik ≥ 0；"
                      "同机任意两次投放间隔 ≥ 1 s；起爆高度不低于 60 m；"
                      "每架无人机至多投放 3 枚。")

    doc.add_heading("5 求解算法", level=1)
    doc.add_paragraph("以 Δt=0.02 s 的时间网格对每枚弹逐时刻计算遮蔽判定，得到有效区间集合；"
                      "决策变量 (θ, v, t_ik, τ_ik) 采用差分进化全局搜索 + 随机扰动局部细化。"
                      "问题 5 先计算 5×3 单弹能力矩阵，枚举全部可行“无人机-导弹”分配，"
                      "再对分配后的每架无人机做至多 3 弹的序列优化。")

    doc.add_heading("6 结果与分析", level=1)

    doc.add_heading("6.1 问题 1", level=2)
    add_table(doc, ["投放点 (m)", "起爆点 (m)", "有效时段 (s)", "时长 (s)"], [[
        "(" + ", ".join(f"{v:.2f}" for v in q1["release"]) + ")",
        "(" + ", ".join(f"{v:.2f}" for v in q1["detonation"]) + ")",
        f"{q1['intervals'][0][0]:.2f}~{q1['intervals'][0][1]:.2f}",
        f"{q1['duration']:.2f}",
    ]])

    doc.add_heading("6.2 问题 2", level=2)
    add_table(doc, ["航向 (°)", "速度 (m/s)", "投放时刻 (s)", "引信延时 (s)",
                    "起爆点 (m)", "有效时段 (s)", "时长 (s)"], [[
        f"{q2['theta']:.1f}", f"{q2['v']:.1f}", f"{q2['t_rel']:.2f}",
        f"{q2['tau']:.2f}",
        "(" + ", ".join(f"{v:.2f}" for v in q2["detonation"]) + ")",
        f"{q2['intervals'][0][0]:.2f}~{q2['intervals'][0][1]:.2f}",
        f"{q2['duration']:.2f}",
    ]])

    doc.add_heading("6.3 问题 3（FY1 三弹）", level=2)
    add_table(doc, ["弹号", "投放时刻 (s)", "投放点 (m)", "起爆点 (m)",
                    "有效时段 (s)", "时长 (s)"], [
        [b["bomb"], f"{b['t_rel']:.2f}",
         "(" + ", ".join(f"{v:.2f}" for v in b["release"]) + ")",
         "(" + ", ".join(f"{v:.2f}" for v in b["detonation"]) + ")",
         "~".join(f"{x:.2f}" for x in b["intervals"][0]) if b["intervals"] else "-",
         f"{b['duration']:.2f}"] for b in q3["bombs"]
    ])
    doc.add_paragraph(f"三弹并集时长：{q3['union_duration']:.2f} s；航向 {q3['theta']:.1f}°，"
                      f"速度 {q3['v']:.1f} m/s。")

    doc.add_heading("6.4 问题 4（三机各一弹）", level=2)
    add_table(doc, ["无人机", "航向 (°)", "速度 (m/s)", "投放时刻 (s)", "引信延时 (s)",
                    "起爆点 (m)", "有效时段 (s)", "时长 (s)"], [
        [d["dkey"], f"{d['theta']:.1f}", f"{d['v']:.1f}", f"{d['t_rel']:.2f}",
         f"{d['tau']:.2f}",
         "(" + ", ".join(f"{v:.2f}" for v in d["detonation"]) + ")",
         "~".join(f"{x:.2f}" for x in d["intervals"][0]) if d["intervals"] else "-",
         f"{d['duration']:.2f}"] for d in q4["drones"]
    ])
    doc.add_paragraph(f"三弹并集时长：{q4['union_duration']:.2f} s。")

    doc.add_heading("6.5 问题 5（5 机多弹、3 导弹）", level=2)
    rows = []
    for mkey, info in q5["per_missile"].items():
        for b in info["rows"]:
            if b["duration"] <= 0:
                continue
            rows.append([b["dkey"], mkey, f"{b['theta']:.1f}", f"{b['v']:.1f}",
                         f"{b['t_rel']:.2f}", f"{b['tau']:.2f}",
                         "(" + ", ".join(f"{v:.2f}" for v in b["detonation"]) + ")",
                         f"{b['duration']:.2f}"])
    add_table(doc, ["无人机", "目标导弹", "航向 (°)", "速度 (m/s)", "投放时刻 (s)",
                    "引信延时 (s)", "起爆点 (m)", "时长 (s)"], rows)
    doc.add_paragraph("各导弹并集时长：M1 为 "
                      f"{q5['per_missile']['M1']['union_duration']:.2f} s，"
                      "M2 为 "
                      f"{q5['per_missile']['M2']['union_duration']:.2f} s，"
                      "M3 为 "
                      f"{q5['per_missile']['M3']['union_duration']:.2f} s；"
                      f"总有效遮蔽时长 {q5['total_union_duration']:.2f} s。")

    doc.add_heading("6.6 结果讨论", level=2)
    doc.add_paragraph("单弹遮蔽时长受云团下沉速度（3 m/s）限制，理论最长约 6.7 s；"
                      "由于无人机速度与投放可达性约束，FY1 单弹最优为 4.84 s。"
                      "三弹或多机策略通过不同起爆点覆盖不同时段窗口，问题 3~5 的并集时长"
                      "分别提高到 5.80 s、13.98 s 和 23.76 s。问题 5 将 5 架无人机按能力"
                      "分配为 M1（FY1、FY4、FY5）、M2（FY2）、M3（FY3），体现了“按导弹分工、"
                      "按时段接力”的投放思想。")

    doc.add_heading("7 模型评价与推广", level=1)
    doc.add_paragraph("模型优点：物理过程清晰、判据可复现、优化结果逐弹可检验；"
                      "差分进化适合目标函数不可导、多峰的遮蔽时长问题。")
    doc.add_paragraph("不足与改进：未考虑空气阻力与云团浓度衰减细节；"
                      "目标参考点取 (0,200,5) 为简化；问题 5 的分配采用代理指标近似，"
                      "可进一步用联合优化或混合整数规划改进；后续可加入风场、导弹机动和"
                      "多波次来袭等扩展情形。")

    doc.add_heading("附录：交付文件", level=1)
    add_table(doc, ["文件", "说明"], [
        ["outputs/result1.xlsx", "问题 3 结果表"],
        ["outputs/result2.xlsx", "问题 4 结果表"],
        ["outputs/result3.xlsx", "问题 5 结果表"],
        ["q1_result.json ~ q5_result.json", "各问题完整数值结果"],
        ["smoke_model.py / solver.py / solve_q5.py", "仿真与优化代码"],
        ["01_赛题拆解.md ~ 05_求解结果汇总.md", "建模过程文档"],
    ])

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
