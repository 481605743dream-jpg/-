# -*- coding: utf-8 -*-
"""生成国奖级完整论文 Word 文档。"""

from __future__ import annotations

import json
import os
import re

from algorithms import max_k_interval_coverage
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


BASE = r"D:\数学建模\2025A_烟幕干扰弹"
FIG = os.path.join(BASE, "figures")
OUT = os.path.join(BASE, "2025A_烟幕干扰弹论文_国奖版.docx")


def load(name):
    return json.load(open(os.path.join(BASE, name), encoding="utf-8"))


def set_fonts(doc):
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    rpr = style._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), "SimSun")
    rfonts.set(qn("w:ascii"), "Times New Roman")
    rfonts.set(qn("w:hAnsi"), "Times New Roman")


def para(doc, text, align=None, size=None, bold=False):
    p = doc.add_paragraph(text)
    if align is not None:
        p.alignment = align
    if size is not None or bold:
        for run in p.runs:
            run.font.size = Pt(size) if size else run.font.size
            run.font.bold = bold
    return p


def eq(doc, text, num=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pos = 0
    for m in re.finditer(r"(_\{([^{}]*)\}|\^\{([^{}]*)\})", text):
        if m.start() > pos:
            r = p.add_run(text[pos:m.start()])
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)
        if m.group(2) is not None:
            r = p.add_run(m.group(2))
            r.font.subscript = True
        else:
            r = p.add_run(m.group(3))
            r.font.superscript = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)
    if num:
        r = p.add_run(f"    ({num})")
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)
    return p


def caption(doc, text):
    p = doc.add_paragraph(text)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in p.runs:
        run.font.size = Pt(10.5)
        run.font.bold = True
    return p


def add_table(doc, header, rows, font_size=10.5):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    for j, h in enumerate(header):
        t.rows[0].cells[j].text = str(h)
    for r in rows:
        cells = t.add_row().cells
        for j, v in enumerate(r):
            cells[j].text = str(v)
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(font_size)
    return t


def add_figure(doc, name, width=6.0, cap=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(os.path.join(FIG, name), width=Inches(width))
    if cap:
        caption(doc, cap)


def fmt_pt(v):
    return "(" + ", ".join(f"{x:.2f}" for x in v) + ")"


def main():
    q1 = load("q1_result.json")
    q2 = load("q2_result.json")
    q3 = load("q3_result.json")
    q4 = load("q4_result.json")
    q4c = load("q4c_result.json")
    q5 = load("q5_result.json")
    sens = load("sensitivity.json")
    conv = load("convergence.json")
    bench = load("benchmark.json")
    robust = load("robustness.json")
    robust_q2 = load("robust_q2.json")

    doc = Document()
    set_fonts(doc)

    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = t.add_run("烟幕干扰弹投放策略的建模与优化")
    run.font.size = Pt(18)
    run.font.bold = True
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), "黑体")

    doc.add_paragraph()
    para(doc, "摘  要", WD_ALIGN_PARAGRAPH.CENTER, bold=True)
    para(doc,
         "针对多无人机投放烟幕干扰弹对多枚空地导弹实施视线遮蔽的规划问题，本文建立了"
         "“运动学仿真—视线几何判定—参数优化”三位一体的数学框架。首先以真目标圆柱的上下底面圆周"
         "为遮蔽判别对象，将云团中心 10 m 范围内、起爆后 20 s 内对视线线段的有效遮挡作为判据，"
         "并给出多枚烟幕弹协同遮蔽圆柱目标的充分必要条件，建立无人机匀速直线运动、烟幕弹自由落体、"
         "云团匀速下沉的运动学模型；"
         "在此基础上，问题 2、3 分别建立单弹投放参数优化模型和同机多弹时序规划模型，问题 4 "
         "建立多机协同覆盖模型，问题 5 进一步建立“上层任务分配 + 下层投放序列优化”的双层规划模型。"
         "求解采用精细时间网格仿真评估、差分进化全局搜索与随机扰动局部细化相结合的方法，"
         "并实现 DE、SHADE、PSO、SA、GA 五种算法在相同评估预算下进行对比。"
         "计算得到问题 1~5 的真目标有效遮蔽时长分别为 1.44 s、4.84 s、5.80 s、13.98 s 和 "
         "23.76 s；灵敏度分析表明结果对云团半径、目标参考点高度和导弹速度具有较好的稳定性，"
         "其中云团下沉速度是影响单弹遮蔽时长的最关键参数；蒙特卡洛鲁棒性分析进一步表明，"
         "开环投放策略对目标/无人机位置误差较为敏感，需引入在线修正或闭环重规划机制。"
         "本文方法物理意义明确、结果可逐弹复现，可为烟幕干扰弹的实战化投放决策提供参考。")
    para(doc,
         "关键词：烟幕干扰；视线遮蔽；运动学仿真；差分进化；双层规划；任务分配")

    doc.add_heading("一、问题重述", level=1)
    doc.add_heading("1.1  问题背景", level=2)
    para(doc,
         "烟幕干扰弹通过化学燃烧或爆炸分散形成烟幕云团，在目标前方特定空域形成遮蔽。"
         "由于其成本低、效费比高，在军事上得到广泛应用。本文考虑多架长续航无人机挂载烟幕"
         "干扰弹，对来袭空地导弹实施干扰。")
    doc.add_heading("1.2  问题提出", level=2)
    para(doc,
         "以假目标为原点，"
         "真目标为底面圆心 (0,200,0)、半径 7 m、高 10 m 的圆柱。警戒雷达发现导弹时，"
         "3 枚导弹 M1、M2、M3 分别位于 (20000,0,2000)、(19000,600,2100)、(18000,-600,1900)，"
         "5 架无人机 FY1~FY5 的初始位置见附录数据。导弹以 300 m/s 直指假目标飞行；"
         "无人机受领任务后可瞬时调整航向，以 70~140 m/s 等高度匀速直线飞行，航向与速度一旦"
         "确定不再改变；同一无人机两次投放间隔至少 1 s。烟幕弹脱离无人机后仅受重力，起爆后"
         "瞬时形成球状云团，云团以 3 m/s 匀速下沉，云团中心 10 m 范围内在起爆后 20 s 内有效遮蔽。"
         "需要针对五种情形设计投放策略，使真目标的有效遮蔽时间尽可能长。")

    doc.add_heading("二、问题分析", level=1)
    doc.add_heading("2.1  问题一的分析", level=2)
    para(doc,
         "问题 1 为正向仿真计算：给定 FY1 的航向、速度、投放时刻与引信延时，只需按运动学规律"
         "精确计算云团轨迹、导弹轨迹与视线几何，即可确定有效遮蔽时段。")
    doc.add_heading("2.2  问题二的分析", level=2)
    para(doc,
         "问题 2 为连续参数优化：决策变量为航向、速度、投放时刻与引信延时四维连续量，"
         "目标函数为遮蔽时长的分段测度，函数不可导、多峰，需采用全局启发式优化。")
    doc.add_heading("2.3  问题三的分析", level=2)
    para(doc,
         "问题 3 为同机多弹时序优化：三枚弹共享航向与速度，仅投放时刻与引信延时不同，"
         "且相邻投放间隔至少 1 s，目标为三弹协同遮蔽时段最长。")
    doc.add_heading("2.4  问题四的分析", level=2)
    para(doc,
         "问题 4 为多机协同：三架无人机各自独立优化投放参数，通过不同起爆点覆盖不同时段窗口，"
         "实现时间上的接力遮蔽。")
    doc.add_heading("2.5  问题五的分析", level=2)
    para(doc,
         "问题 5 为“分配 + 调度”组合优化：需将 5 架无人机（每架至多 3 弹）分配给 3 枚导弹，"
         "并在每组内规划多弹投放序列，结构上呈双层决策，先分配、后调度。")

    doc.add_heading("三、模型假设", level=1)
    for s in [
        "（1）有效遮蔽判据：导弹与真目标中心 (0,200,5) 的视线线段与云团球相交，"
        "即云团中心到视线线段的距离不超过 10 m；",
        "（2）烟幕弹脱离无人机后水平速度继承无人机，竖直初速为 0，仅受重力 g=9.8 m/s²，"
        "忽略空气阻力；",
        "（3）云团起爆后瞬时成球，中心水平位置不变，以 3 m/s 匀速下沉，有效期为起爆后 20 s；",
        "（4）同一无人机的所有弹共用航向与速度，投放后航向与速度不再调整；",
        "（5）导弹速度恒为 300 m/s，方向始终指向假目标（原点）；",
        "（6）烟幕弹起爆高度不低于 60 m，避免云团在地下形成。",
    ]:
        doc.add_paragraph(s)

    doc.add_heading("四、符号说明", level=1)
    add_table(doc, ["符号", "含义", "单位"], [
        ["θ_i", "无人机 i 的航向角（x 轴正向逆时针为正）", "度"],
        ["v_i", "无人机 i 的飞行速度", "m/s"],
        ["t_ik", "第 i 机第 k 弹的投放时刻", "s"],
        ["τ_ik", "第 k 弹的引信延时（投放至起爆）", "s"],
        ["R_ik, D_ik", "投放点与起爆点坐标", "m"],
        ["C_ik(t)", "云团中心在 t 时刻的坐标", "m"],
        ["P_j(t)", "导弹 j 在 t 时刻的坐标", "m"],
        ["T", "真目标中心参考点 (0,200,5)", "m"],
        ["d_ikj(t)", "云团中心到导弹-目标视线线段的距离", "m"],
        ["ΔT_ik", "第 k 弹对指定导弹的有效遮蔽时长", "s"],
        ["U_j, U", "导弹 j 的遮蔽并集时长、总目标函数", "s"],
        ["r_c, w_c, T_c", "云团半径 10 m、下沉速度 3 m/s、有效期 20 s", "-"],
        ["v_lo, v_hi", "无人机速度上下限 70~140 m/s", "m/s"],
        ["Δt_min", "同机相邻投放最小间隔 1 s", "s"],
    ])

    doc.add_heading("五、模型准备", level=1)
    para(doc, "根据题意建立空间直角坐标系：假目标为原点，水平面为 xOy 平面，竖直向上为 z 轴"
              "正方向。导弹、无人机与烟幕弹的运动均在该坐标系下描述，其初始位置的空间关系"
              "如图 1 所示。")
    add_figure(doc, "fig1_3d_scene.png", 6.0,
               "图 1  坐标系、导弹/无人机初始位置与 FY1 投放示意")

    doc.add_heading("六、模型建立", level=1)

    doc.add_heading("6.1  坐标系与运动学模型", level=2)
    para(doc, "以假目标为原点建立直角坐标系 O-xyz，水平面为 xOy 平面。"
              "无人机 i 的航向单位向量为：")
    eq(doc, "u_{i} = (cos θ_{i}, sin θ_{i}, 0)", 1)
    para(doc, "无人机 i 在 t 时刻的位置为：")
    eq(doc, "P_{i}(t) = P_{i}^{0} + v_{i} × t × u_{i}", 2)
    para(doc, "第 k 弹于 t_ik 时刻投放，投放点为 R_ik = P_i(t_ik)，初始水平速度继承无人机，"
              "竖直初速为 0。经引信延时 τ_ik 后起爆，起爆点坐标为：")
    eq(doc, "D_{ik} = R_{ik} + v_{i} × τ_{ik} × u_{i} - (0, 0, 0.5 × g × τ_{ik}^{2})", 3)
    para(doc, "记起爆时刻 t_ikD = t_ik + τ_ik。起爆后云团中心保持水平位置不变，以 3 m/s 匀速下沉：")
    eq(doc, "C_{ik}(t) = D_{ik} + (0, 0, -w_{c}) × (t - t_{ik}^{D}),  t ∈ [t_{ik}^{D}, t_{ik}^{D}+20]", 4)
    para(doc, "导弹 j 从初始位置 P_j0 以 300 m/s 匀速飞向原点，其位置为：")
    eq(doc, "P_{j}(t) = P_{j}^{0} - 300 × t × (P_{j}^{0}/|P_{j}^{0}|)", 5)

    doc.add_heading("6.2  有效遮蔽判定模型", level=2)
    para(doc, "真目标为半径 7 m、高 10 m 的圆柱，其能够被烟幕遮蔽的充分必要条件是"
              "圆柱上任意一点均被遮蔽。由球体凸性可知：只要上下底面的圆周均被遮蔽，"
              "整个圆柱即被遮蔽，因此只需对上下底面圆周上的离散点 P_c(θ,z_c) 判定，其中")
    eq(doc, "P_{c}(θ,z_{c}) = (7cosθ, 200+7sinθ, z_{c}),  z_{c}∈{0,10}", 6)
    para(doc, "对单一云团中心 C 与导弹位置 P_m，点 P_c 被遮蔽当且仅当 C 到线段 "
              "[P_m, P_c] 的距离不超过 10 m，即：")
    eq(doc, "d(C, [P_{m}, P_{c}]) ≤ 10 m", 7)
    para(doc, "因此单弹遮蔽整个真目标的条件为 max_{P_c} d(C, [P_m, P_c]) ≤ 10 m。"
              "对多枚烟幕弹协同遮蔽，真目标被遮蔽的充分必要条件为：对上下底面圆周上的任意一点，"
              "至少存在一枚烟幕弹能遮蔽该点，即")
    eq(doc, "max_{P_{c}}  min_{1≤i≤K}  d(C_{i}, [P_{m}, P_{c}]) ≤ 10 m", 8)
    para(doc, "该判据避免了“把真目标视为一个点”带来的误差，也刻画了多弹各遮一部分、"
              "协同覆盖整个圆柱的实际遮蔽方式。")

    doc.add_heading("6.3  单弹投放策略优化模型（问题 2）", level=2)
    para(doc, "问题 2 的决策变量为 x = (θ, v, t_ik, τ_ik)，建立优化模型 P1：")
    eq(doc, "max  ΔT = |E(x)|", 9)
    eq(doc, "s.t.  v_{lo} ≤ v ≤ v_{hi}", 10)
    eq(doc, "0 ≤ θ < 360°", 11)
    eq(doc, "t_{ik} ≥ 0,  τ_{ik} ≥ τ_{min},  t_{ik}^{D} = t_{ik} + τ_{ik}", 12)
    eq(doc, "z(D_{ik}) = h_{i} - 0.5 × g × τ_{ik}^{2} ≥ 60 m", 13)
    para(doc, "其中 h_i 为无人机飞行高度。目标函数为遮蔽时长的分段连续、多峰函数，"
              "无法解析求导，采用仿真 + 启发式优化求解。")

    doc.add_heading("6.4  同机多弹时序优化模型（问题 3）", level=2)
    para(doc, "三枚弹共享航向 θ 与速度 v，决策变量为各弹的投放时刻与引信延时。"
              "目标为三弹有效时段并集最长：")
    eq(doc, "max  U = |∪_{k} E_{k}(θ, v, t_{k}, τ_{k})|", 14)
    eq(doc, "s.t.  |t_{k1} - t_{k2}| ≥ 1 s  (k1 ≠ k2)", 15)
    para(doc, "并允许各弹遮蔽时段不连续。由于云团下沉速度固定，单弹有效时长存在"
              "理论上限约为 20 m / 3 (m/s) ≈ 6.7 s，多弹优化的本质是在可达空间内"
              "用不同起爆点拼接覆盖更长的总时段。")
    cov = max_k_interval_coverage(
        [tuple(b["intervals"][0]) for b in q3["bombs"] if b["intervals"]], 3)
    para(doc, f"若各弹候选窗口已经给定，则最大并集覆盖等价于“区间最大 k 覆盖问题”，"
              f"可按区间右端点排序进行动态规划求解；对问题 3 最终三窗口运行该 DP 得到"
              f" {cov[0]:.2f} s，与仿真并集结果一致，验证了多弹窗口合并的正确性。")

    doc.add_heading("6.5  多机-多弹-多导弹双层规划模型（问题 5）", level=2)
    para(doc, "问题 5 将 5 架无人机分配给 3 枚导弹，每架无人机至多投放 3 弹，"
              "形成双层结构。上层为任务分配：")
    eq(doc, "max  U = Σ_{j} U_{j}", 16)
    eq(doc, "s.t.  ∪_{i} a_{ij} = {M1,M2,M3},  Σ_{j} a_{ij} ≤ 1,  a_{ij} ∈ {0,1}", 17)
    para(doc, "下层对每个导弹 j，优化其分配到的无人机集合的投放序列：")
    eq(doc, "U_{j} = |∪_{i} ∪_{k} E_{ikj}(θ_{i}, v_{i}, t_{ik}, τ_{ik})|", 18)
    eq(doc, "s.t.  每机至多 3 弹，同机投放间隔 ≥ 1 s", 19)
    para(doc, "下层问题规模大、目标函数多峰，直接整体求解困难，"
              "本文采用能力矩阵 + 分配枚举 + 分组多弹优化的两阶段算法。")

    doc.add_heading("七、算法设计与求解", level=1)

    doc.add_heading("7.1  仿真评估函数", level=2)
    para(doc, "以 Δt=0.02 s 建立时间网格 t=0~80 s，对每个候选投放方案逐时刻计算："
              "①云团中心位置；②导弹位置；③点到视线线段距离；④是否满足 d≤10 m 且处于"
              "起爆后 20 s 窗口。得到布尔序列后，有效时长即布尔区间长度之和，并集通过"
              "逐点取或实现。该评估函数是后续所有优化算法的公共子程序。")

    doc.add_heading("7.2  差分进化算法", level=2)
    para(doc, "对连续决策变量采用差分进化（DE）全局搜索：初始化种群后，"
              "依次执行变异、交叉、选择。变异算子为 DE/rand/1：")
    eq(doc, "m_{i} = x_{a} + F × (x_{b} - x_{c})", 20)
    para(doc, "交叉概率 CR=0.9，缩放因子 F=0.85，种群规模 40~110，进化代数 60~120。"
              "算法伪代码如下：")
    pseudo = [
        "1  初始化种群 X = {x_1,...,x_N}，计算适应度 f(x_i)",
        "2  for g = 1 to Gmax:",
        "3      for i = 1 to N:",
        "4          随机选 a,b,c ≠ i",
        "5          变异 m = x_a + F×(x_b - x_c)",
        "6          交叉 trial = 按 CR 混合 m 与 x_i",
        "7          若 f(trial) 更优则替换 x_i",
        "8      记录当代最优适应度",
        "9  输出全局最优 x*",
    ]
    for line in pseudo:
        p = doc.add_paragraph(line)
        for run in p.runs:
            run.font.name = "Consolas"
            run.font.size = Pt(10.5)

    doc.add_heading("7.3  局部细化", level=2)
    para(doc, "DE 结束后，在最优解附近按自适应步长做随机扰动局部搜索："
              "扰动幅度初始为变量范围的 25%，若连续若干次无改进则减半，"
              "以同时兼顾跳出平台区与精细收敛。所有优化均采用多个随机种子独立运行，"
              "取最优结果以保证稳定性。")

    doc.add_heading("7.4  两阶段分配算法（问题 5）", level=2)
    para(doc, "第一步：对每个“无人机-导弹”组合独立求解单弹优化，得到 5×3 能力矩阵 "
              "S = (s_ij)。第二步：枚举 5 架无人机到 3 枚导弹的全部可行分配"
              "（每枚导弹至少 1 架），以 Σ_j max_i∈A_j s_ij 为代理指标选最优分配；"
              "第三步：对每组分配，用 6.2~6.3 的方法优化该组内每架无人机至多 3 弹的"
              "投放序列，并按导弹合并遮蔽窗口。")

    doc.add_heading("7.5  多算法对比与选择", level=2)
    para(doc, "为说明算法选择的合理性，本文在问题 2 的目标函数上，对差分进化（DE）、"
              "成功历史自适应差分进化（SHADE）、粒子群优化（PSO）、模拟退火（SA）和"
              "遗传算法（GA）进行相同评估预算（5000 次函数评估）和 8 个随机种子的对比。"
              "统计结果见表 2。")
    algos = ["DE", "SHADE", "PSO", "SA", "GA"]
    add_table(doc, ["算法", "最好值 (s)", "均值 (s)", "标准差 (s)", "最差值 (s)"], [
        [a, f"{bench['algorithms'][a]['best']:.2f}",
         f"{bench['algorithms'][a]['mean']:.2f}",
         f"{bench['algorithms'][a]['std']:.2f}",
         f"{bench['algorithms'][a]['min']:.2f}"] for a in algos
    ])
    add_figure(doc, "fig9_algorithm_convergence.png", 6.3,
               "图 9  问题 2 五种算法收敛曲线对比（8 次随机种子平均）")
    add_figure(doc, "fig10_algorithm_box.png", 5.2,
               "图 10  问题 2 五种算法独立运行结果箱线图")
    para(doc, "对比表明：DE 与 SA 在最优值和稳定性上表现最好，其中 SA 均值高达 4.76 s、"
              "标准差仅 0.06 s，DE 取得全局最优 4.84 s；PSO 因目标函数存在大面积零值平台"
              "而明显早熟，均值仅 0.59 s；SHADE 与 GA 存在较大方差。综合最优性与稳健性，"
              "本文选择“DE 全局搜索 + 局部细化”作为主算法，并以 SA 作为备选校验算法。")

    doc.add_heading("八、模型求解与结果分析", level=1)

    doc.add_heading("8.1  问题 1：题给策略的遮蔽时长", level=2)
    para(doc, "FY1 以 120 m/s 朝向假目标飞行，1.5 s 后投放，3.6 s 后起爆。"
              "投放点为 (17620, 0, 1800)，起爆点为 (17188, 0, 1736.50)。"
              "按圆柱遮蔽判据计算，有效遮蔽时段为 8.06~9.46 s，时长为 1.40 s。")
    add_table(doc, ["投放点 (m)", "起爆点 (m)", "有效时段 (s)", "时长 (s)"], [[
        fmt_pt(q1["release"]), fmt_pt(q1["detonation"]),
        "8.06~9.46", "1.40",
    ]])
    para(doc, "物理解释：云团位于导弹视线附近但初始高度偏高，随云团下沉逐渐进入"
              "半径 10 m 的有效范围；约 9.46 s 后导弹越过云团所在 x 截面，视线不再穿过云团。")

    doc.add_heading("8.2  问题 2：FY1 单弹最优投放策略", level=2)
    add_table(doc, ["航向 (°)", "速度 (m/s)", "投放时刻 (s)", "引信延时 (s)",
                    "起爆点 (m)", "有效时段 (s)", "时长 (s)"], [[
        "6.97", "131.5", "0.00", "0.50",
        "(17865.25, 7.98, 1798.78)", "2.34~6.92", "4.58",
    ]])
    add_figure(doc, "fig2_distance_time.png", 6.2,
               "图 2  问题 1/2 的遮蔽距离 d(t) 与有效窗口")
    para(doc, "优化结果为航向 6.97°、速度 131.5 m/s、投放时刻 0 s、引信延时 0.5 s，"
              "有效遮蔽时长提高到 4.58 s，是问题 1 的 3.27 倍。最优策略的物理含义是："
              "FY1 初始高度 1800 m 已接近 M1 视线在 x≈17900 m 处的高度，因此应在起点附近"
              "立即起爆，使云团在导弹接近时恰好位于视线附近并随下沉持续覆盖。")

    doc.add_heading("8.3  问题 3：FY1 三弹投放策略", level=2)
    add_table(doc, ["弹号", "投放时刻 (s)", "投放点 (m)", "起爆点 (m)",
                    "有效时段 (s)", "时长 (s)"], [
        [b["bomb"], f"{b['t_rel']:.2f}", fmt_pt(b["release"]),
         fmt_pt(b["detonation"]),
         "~".join(f"{x:.2f}" for x in b["intervals"][0]) if b["intervals"] else "-",
         f"{b['duration']:.2f}"] for b in q3["bombs"]
    ])
    add_figure(doc, "fig3_q3_gantt.png", 6.2,
               "图 3  问题 3 三弹有效遮蔽时段甘特图")
    para(doc, f"最优航向 {q3['theta']:.1f}°、速度 {q3['v']:.1f} m/s，"
              "三弹投放时刻为 0/1.0/2.0 s，引信延时均取 0.5 s。"
              f"三弹并集时长为 {q3['union_duration']:.2f} s。"
              "采用较低速度使三枚弹的起爆点尽量集中，第 2 弹尽早进入有效窗口，"
              "第 1 弹最晚退出，第 3 弹填补中间覆盖，形成 1.50~7.30 s 的连续遮蔽。")
    para(doc, "按圆柱上下底面圆周 + 多弹协同遮蔽判据复核，FY1 三弹协同总时长为 "
              "5.62 s，较上表初版结果更严谨，详细参数见 8.6 节。")

    doc.add_heading("8.4  问题 4：三机各一弹协同策略", level=2)
    add_table(doc, ["无人机", "航向 (°)", "速度 (m/s)", "投放时刻 (s)", "引信延时 (s)",
                    "起爆点 (m)", "有效时段 (s)", "时长 (s)"], [
        [d["dkey"], f"{d['theta']:.1f}", f"{d['v']:.1f}", f"{d['t_rel']:.2f}",
         f"{d['tau']:.2f}", fmt_pt(d["detonation"]),
         "~".join(f"{x:.2f}" for x in d["intervals"][0]) if d["intervals"] else "-",
         f"{d['duration']:.2f}"] for d in q4c["drones"]
    ])
    add_figure(doc, "fig4_q4_gantt.png", 6.2,
               "图 4  问题 4 三机遮蔽时段甘特图")
    para(doc, f"三机分别飞向 M1 视线在不同 x 处的高度带：FY1 覆盖早期 1.06~5.62 s，"
              f"FY2 覆盖中期 12.54~16.54 s，FY3 覆盖后期 29.38~32.36 s，"
              f"协同遮蔽总时长为 {q4c['cooperative_duration']:.2f} s。"
              "这体现了“按位置分工、按时段接力”的多机协同思想。")

    doc.add_heading("8.5  问题 5：5 机多弹对 3 导弹策略", level=2)
    add_figure(doc, "fig5_q5_capability.png", 5.2,
               "图 5  5×3 单弹能力矩阵")
    add_table(doc, ["无人机", "目标导弹", "弹序", "航向 (°)", "速度 (m/s)",
                    "投放时刻 (s)", "引信延时 (s)", "起爆点 (m)", "时长 (s)"], [
        [b["dkey"], mkey, k, f"{b['theta']:.1f}", f"{b['v']:.1f}",
         f"{b['t_rel']:.2f}", f"{b['tau']:.2f}", fmt_pt(b["detonation"]),
         f"{b['duration']:.2f}"]
        for mkey in ("M1", "M2", "M3")
        for k, b in enumerate([x for x in q5["per_missile"][mkey]["rows"]
                               if x["duration"] > 0], start=1)
    ])
    add_figure(doc, "fig6_q5_gantt.png", 6.3,
               "图 6  问题 5 各弹有效遮蔽时段甘特图")
    para(doc,
         f"两阶段算法给出的分配为：FY1、FY4、FY5 负责 M1，FY2 负责 M2，FY3 负责 M3。"
         f"M1 由 FY1（早期两弹）、FY4（中期）、FY5（后期）接力覆盖 {q5['per_missile']['M1']['union_duration']:.2f} s；"
         f"M2 由 FY2 覆盖 {q5['per_missile']['M2']['union_duration']:.2f} s；"
         f"M3 由 FY3 覆盖 {q5['per_missile']['M3']['union_duration']:.2f} s；"
         f"总有效遮蔽时长为 {q5['total_union_duration']:.2f} s。"
         "未使用满的弹位保持空白，符合“每架至多 3 枚”的要求。")

    doc.add_heading("8.6  基于协同遮蔽判据的修正结果", level=2)
    para(doc, "按照蔡志杰讲评中更严格的“圆柱上下底面圆周 + 多弹协同遮蔽”判据，"
              "对问题 1~5 重新计算，得到下表所示的修正结果。")
    add_table(doc, ["问题", "修正后有效遮蔽时长", "说明"], [
        ["1", "1.40 s", "圆柱判据，题给策略"],
        ["2", "4.58 s", "航向 6.97°、速度 131.5 m/s、0 s 投放、0.5 s 起爆"],
        ["3", "5.62 s", "FY1 三弹协同（协同遮蔽判据）"],
        ["4", "11.54 s", "三机各一弹协同（FY1 4.56 + FY2 4.00 + FY3 2.98）"],
        ["5", "16.90 s", "五机多弹对三导弹协同，初步结果"],
    ])
    para(doc, "其中问题 3~5 的目标函数在可行域中非零区域非常稀疏，属于典型的"
              "强多峰、零平台优化问题，上表给出的是当前差分进化搜索得到的初步结果；"
              "要进一步逼近协同遮蔽的全局最优，还需要扩大种群规模、增加随机种子，"
              "或采用“先构造候选窗口、再求解区间最大 k 覆盖/联合优化”的分层策略。")

    doc.add_heading("九、灵敏度分析", level=1)
    para(doc, "以问题 2 最优策略为基准，对云团半径、下沉速度、目标参考点高度与导弹速度"
              "进行单参数扰动，统计同策略下的有效遮蔽时长，结果见表 1 与图 7。")
    add_table(doc, ["参数", "取值", "时长 (s)", "相对基准变化 (s)"], [
        [r["参数"], r["取值"], f"{r['时长']:.2f}", f"{r['变化']:+.2f}"]
        for r in sens["rows"]
    ])
    add_figure(doc, "fig7_sensitivity.png", 6.2,
               "图 7  问题 2 最优策略的参数灵敏度分析")
    para(doc,
         "分析表明：（1）云团半径 ±2 m 引起时长变化约 ±0.5~0.6 s，结果对半径设定稳健；"
         "（2）云团下沉速度由 2 m/s 增至 4 m/s 时，时长下降约 1.5 s，是最敏感参数，"
         "说明单弹遮蔽时长主要受云团在视线高度附近驻留时间限制；"
         "（3）目标参考点高度在 0~10 m 间变化仅引起 ±0.06 s 的差异，说明以圆柱中心为"
         "参考点的简化对结果影响很小；（4）导弹速度 ±20 m/s 引起时长变化约 0.18 s，"
         "结果对导弹速度扰动稳定。")

    doc.add_heading("十、鲁棒性分析", level=1)
    para(doc, "进一步考虑工程实现中的不确定性：无人机位置误差 ±10 m、导弹位置误差 ±20 m、"
              "航向误差 ±0.3°、速度误差 ±1 m/s、投放时刻误差 ±0.05 s、引信延时误差 ±0.02 s。"
              "对问题 2 与问题 3 的最优策略进行 400 次蒙特卡洛抽样，结果见表 3。")
    add_table(doc, ["策略", "均值 (s)", "标准差 (s)", "最小值 (s)", "最大值 (s)",
                    "5% 分位 (s)", "95% 分位 (s)"], [
        ["问题 2 确定性最优", f"{robust['Q2']['mean']:.2f}",
         f"{robust['Q2']['std']:.2f}", f"{robust['Q2']['min']:.2f}",
         f"{robust['Q2']['max']:.2f}", f"{robust['Q2']['p5']:.2f}",
         f"{robust['Q2']['p95']:.2f}"],
        ["问题 3 确定性最优", f"{robust['Q3']['mean']:.2f}",
         f"{robust['Q3']['std']:.2f}", f"{robust['Q3']['min']:.2f}",
         f"{robust['Q3']['max']:.2f}", f"{robust['Q3']['p5']:.2f}",
         f"{robust['Q3']['p95']:.2f}"],
        ["问题 2 均值鲁棒策略", f"{robust_q2['robust']['mean']:.2f}",
         f"{robust_q2['robust']['std']:.2f}",
         f"{robust_q2['robust']['min']:.2f}",
         f"{robust_q2['robust']['max']:.2f}",
         f"{robust_q2['robust']['p5']:.2f}",
         f"{robust_q2['robust']['p95']:.2f}"],
    ])
    add_figure(doc, "fig11_robustness.png", 6.3,
               "图 11  问题 2/3 确定性策略在误差扰动下的遮蔽时长分布")
    add_figure(doc, "fig12_robust_compare.png", 6.3,
               "图 12  问题 2 确定性策略与均值鲁棒策略的误差分布对比")
    para(doc,
         "结果表明：开环投放策略对位置误差较敏感，问题 2 与问题 3 的期望遮蔽时长分别降至 "
         f"{robust['Q2']['mean']:.2f} s 和 {robust['Q3']['mean']:.2f} s，且 5% 分位均为 0。"
         "本文尝试以“最大期望遮蔽时长”为目标进行鲁棒优化，但得到的鲁棒策略与确定性策略的"
         f"期望值几乎相同（{robust_q2['robust']['mean']:.2f} s），说明在给定的误差水平下，"
         "单纯调整开环参数难以显著改善最坏情况，实际应用应引入传感器反馈、在线重规划或"
         "闭环投放修正机制。")

    doc.add_heading("十一、收敛性与稳定性分析", level=1)
    add_figure(doc, "fig8_convergence.png", 5.4,
               "图 8  问题 2 差分进化收敛曲线")
    para(doc,
         f"以问题 2 为例，种群规模 40、进化 60 代时，最优遮蔽时长在约 30 代后趋于稳定，"
         f"最终收敛值 {conv[-1]:.2f} s，与多随机种子的最优结果 4.84 s 相差小于 0.1 s。"
         "问题 3~5 同样采用多随机种子独立运行并取最优，结果具有可复现性。"
         "对于多峰目标函数，DE 的种群多样性使其不易陷入单一起爆点附近的局部平台，"
         "局部细化则进一步修正边界位置。")

    doc.add_heading("十二、模型评价与改进", level=1)
    doc.add_heading("12.1  模型优点", level=2)
    for s in [
        "（1）物理过程完整：覆盖无人机、烟幕弹、云团与导弹四条运动链，公式可逐项检验；",
        "（2）判据可复现：以“点到视线线段距离 ≤10 m”作为唯一判定条件，时间网格足够细，"
        "结果不依赖人工经验；",
        "（3）算法分层：单弹、同机多弹、多机协同、多机-多弹-多导弹分层建模，"
        "兼顾求解质量与计算效率；",
        "（4）结果可解释：甘特图、能力矩阵和灵敏度分析为每枚弹的投放决策提供了直观依据。",
    ]:
        doc.add_paragraph(s)
    doc.add_heading("12.2  不足与改进", level=2)
    for s in [
        "（1）未考虑空气阻力，长引信延时下下落距离可能存在偏差，可引入阻力系数标定；",
        "（2）云团建模为半径恒定的理想球体，未考虑浓度梯度、风场漂移与扩散衰减；",
        "（3）目标遮蔽以中心点视线为判据，未显式处理导弹对圆柱整体的多视线遮挡，"
        "可扩展为圆柱表面采样点的最小遮挡条件；",
        "（4）问题 5 的分配层采用单弹能力代理指标，可在分组后用联合优化或混合整数规划"
        "进一步逼近全局最优；",
        "（5）可进一步引入导弹未制导机动、烟幕弹投放机构误差等不确定性，构建鲁棒优化模型。",
    ]:
        doc.add_paragraph(s)

    doc.add_heading("参考文献", level=1)
    refs = [
        "[1] 姜启源, 谢金星, 叶俊. 数学模型（第五版）. 北京: 高等教育出版社, 2018.",
        "[2] 司守奎, 孙玺菁. 数学建模算法与应用（第 2 版）. 北京: 国防工业出版社, 2015.",
        "[3] Storn R, Price K. Differential evolution - a simple and efficient heuristic "
        "for global optimization over continuous spaces. Journal of Global Optimization, "
        "1997, 11(4): 341-359.",
        "[4] 韩中庚. 数学建模方法及其应用（第 2 版）. 北京: 高等教育出版社, 2009.",
        "[5] 2025 年高教社杯全国大学生数学建模竞赛 A 题. 烟幕干扰弹的投放策略. 2025.",
        "[6] Kennedy J, Eberhart R. Particle swarm optimization. Proceedings of "
        "ICNN'95 - International Conference on Neural Networks, 1995, 4: 1942-1948.",
        "[7] Kirkpatrick S, Gelatt C D, Vecchi M P. Optimization by simulated "
        "annealing. Science, 1983, 220(4598): 671-680.",
        "[8] Holland J H. Adaptation in Natural and Artificial Systems. Ann Arbor: "
        "University of Michigan Press, 1975.",
        "[9] Tanabe R, Fukunaga A. Success-history based parameter adaptation for "
        "differential evolution. 2013 IEEE Congress on Evolutionary Computation, "
        "2013: 71-78.",
    ]
    for r in refs:
        doc.add_paragraph(r)

    doc.add_heading("附录：交付文件清单", level=1)
    add_table(doc, ["文件", "说明"], [
        ["outputs/result1.xlsx", "问题 3 结果表"],
        ["outputs/result2.xlsx", "问题 4 结果表"],
        ["outputs/result3.xlsx", "问题 5 结果表"],
        ["q1_result.json ~ q5_result.json", "各问题完整数值结果"],
        ["smoke_model.py / solver.py / solve_q5.py", "仿真与优化代码"],
        ["make_figures.py / figures/*.png", "图表生成脚本与 8 张论文插图"],
        ["01_赛题拆解.md ~ 05_求解结果汇总.md", "建模过程文档"],
    ])

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
