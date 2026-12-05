from io import BytesIO
from datetime import datetime, time, timedelta
import pandas as pd
import streamlit as st

st.set_page_config(page_title="收银排岗与替饭 AI 小助手", layout="wide")


def parse_hm(val: str) -> time:
    s = str(val).strip().replace("：", ":")
    parts = s.split(":")
    h = int(parts[0])
    m = int(parts[1]) if len(parts) > 1 else 0
    return time(h, m)


def parse_shift(shift_str: str):
    if shift_str is None or pd.isna(shift_str):
        raise ValueError("存在空班次，请检查表格中是否有空白行或未填班次的人员")
    cleaned = (
        str(shift_str)
        .strip()
        .replace("：", ":")
        .replace("—", "-")
        .replace("–", "-")
        .replace("~", "-")
        .replace("至", "-")
    )
    parts = [x.strip() for x in cleaned.split("-") if x.strip()]
    if len(parts) != 2:
        raise ValueError(f"班次格式无法识别：'{shift_str}'（请填写如 9:00-17:45 的起止时间格式）")
    start_s, end_s = parts[0], parts[1]
    start_t = parse_hm(start_s)
    end_t = parse_hm(end_s)
    base_date = datetime(2026, 1, 1)
    start_dt = datetime.combine(base_date, start_t)
    end_dt = datetime.combine(base_date, end_t)
    if end_dt <= start_dt:
        end_dt += timedelta(days=1)
    duration_hours = (end_dt - start_dt).total_seconds() / 3600.0
    return start_dt, end_dt, duration_hours, f"{start_t.strftime('%H:%M')}-{end_t.strftime('%H:%M')}"


def is_known_part_time_shift(shift_label: str, dur_h: float) -> bool:
    return shift_label in {"09:00-13:00", "09:15-13:15", "18:00-22:00"} or dur_h <= 4.5


def parse_int_list(text: str):
    res = []
    for part in str(text).replace("，", ",").split(","):
        part = part.strip()
        if part.isdigit():
            res.append(int(part))
    return res


def get_default_roster() -> pd.DataFrame:
    # A-Z 共26人：12个早班(A-L) + 2个中班(M-N) + 12个晚班(O-Z)
    # 全职晚班最晚 12:45-21:30（8.75h）；兼职仅限 9:00-13:00、9:15-13:15、18:00-22:00
    rows = [
        # 12 个早班 (A-L, <10:00)
        {"姓名": "A", "班次": "9:00-13:00", "兼职": True, "高产会籍": False, "辅助位备注": "28补"},
        {"姓名": "B", "班次": "9:00-17:45", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "C", "班次": "9:15-13:15", "兼职": True, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "D", "班次": "9:15-18:00", "兼职": False, "高产会籍": True, "辅助位备注": ""},
        {"姓名": "E", "班次": "9:30-18:15", "兼职": False, "高产会籍": True, "辅助位备注": ""},
        {"姓名": "F", "班次": "9:30-18:15", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "G", "班次": "9:30-18:15", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "H", "班次": "9:30-18:15", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "I", "班次": "9:30-18:15", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "J", "班次": "9:45-18:30", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "K", "班次": "9:45-18:30", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "L", "班次": "9:45-18:30", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        # 2 个中班 (M-N, 10:00-11:59)
        {"姓名": "M", "班次": "10:00-18:45", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "N", "班次": "11:00-19:45", "兼职": False, "高产会籍": True, "辅助位备注": ""},
        # 12 个晚班 (O-Z, >=12:00，全职最晚 12:45-21:30，兼职 18:00-22:00)
        {"姓名": "O", "班次": "12:00-20:45", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "P", "班次": "12:15-21:00", "兼职": False, "高产会籍": True, "辅助位备注": ""},
        {"姓名": "Q", "班次": "12:30-21:15", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "R", "班次": "12:45-21:30", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "S", "班次": "12:45-21:30", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "T", "班次": "12:45-21:30", "兼职": False, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "U", "班次": "18:00-22:00", "兼职": True, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "V", "班次": "18:00-22:00", "兼职": True, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "W", "班次": "18:00-22:00", "兼职": True, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "X", "班次": "18:00-22:00", "兼职": True, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "Y", "班次": "18:00-22:00", "兼职": True, "高产会籍": False, "辅助位备注": ""},
        {"姓名": "Z", "班次": "18:00-22:00", "兼职": True, "高产会籍": False, "辅助位备注": ""},
    ]
    return pd.DataFrame(rows)


def build_default_traffic_df(preset: str = "常规") -> pd.DataFrame:
    slots = []
    cur = datetime(2026, 1, 1, 8, 30)
    end = datetime(2026, 1, 1, 22, 0)
    while cur < end:
        nxt = cur + timedelta(minutes=30)
        hm = cur.strftime("%H:%M")
        if ("11:30" <= hm < "12:30") or ("15:30" <= hm < "16:30") or ("18:30" <= hm < "20:30"):
            level = "高"
            min_keep = 8
            max_leave = 3
        elif "13:30" <= hm < "14:30":
            level = "低"
            min_keep = 3
            max_leave = 10
        else:
            level = "中"
            min_keep = 6
            max_leave = 5

        if preset == "客流激增（防排队收紧）":
            level = "高"
            min_keep += 3
            max_leave = max(1, max_leave - 2)
        elif preset == "客流走低（加快换饭）":
            level = "低"
            min_keep = max(2, min_keep - 2)
            max_leave = min(15, max_leave + 4)

        slots.append({
            "时段": f"{cur.strftime('%H:%M')}-{nxt.strftime('%H:%M')}",
            "客流档位": level,
            "最低保留在岗": min_keep,
            "单次最多离岗": max_leave,
        })
        cur = nxt
    return pd.DataFrame(slots)


def get_slot_rule(dt: datetime, traffic_df: pd.DataFrame, mode: str):
    target_str = dt.strftime("%H:%M")
    matched_min_keep = 6
    matched_max_leave = 5
    matched_level = "中"
    for _, row in traffic_df.iterrows():
        s_part = str(row["时段"]).split("-")[0].strip()
        if s_part <= target_str:
            matched_level = str(row["客流档位"])
            matched_min_keep = int(row["最低保留在岗"])
            matched_max_leave = int(row["单次最多离岗"])

    if matched_level == "高":
        matched_max_leave = min(matched_max_leave, 3)
    elif matched_level == "低":
        matched_max_leave = max(matched_max_leave, 8)

    if mode == "偏保守（防排队优先）":
        matched_min_keep += 2
        matched_max_leave = max(1, matched_max_leave - 2)
    elif mode == "偏宽松（加速轮休）":
        matched_min_keep = max(1, matched_min_keep - 2)
        matched_max_leave += 3
    return matched_level, matched_min_keep, matched_max_leave


def assign_initial_posts(staff_list, active_registers, vip_registers, double_first=True):
    used_posts = set()
    vip_pool = [p for p in vip_registers if p in active_registers]
    if double_first:
        even_pool = [p for p in active_registers if p % 2 == 0 and p not in vip_pool]
        odd_pool = [p for p in active_registers if p % 2 == 1 and p not in vip_pool]
        normal_pool = even_pool + odd_pool
    else:
        normal_pool = [p for p in active_registers if p not in vip_pool]

    def pick_from(pool):
        for p in pool:
            if p not in used_posts:
                used_posts.add(p)
                return str(p)
        return "机动"

    nine_am_candidates = [
        s for s in staff_list
        if s["start_dt"].strftime("%H:%M") == "09:00" and not s["no_meal"] and not s["aux_note"]
    ]
    if nine_am_candidates and 28 in active_registers and 28 not in used_posts:
        nine_am_candidates[0]["post"] = "28"
        used_posts.add(28)

    aux_candidates = [s for s in staff_list if s["aux_note"]]
    if aux_candidates:
        part_time_aux = [s for s in aux_candidates if s["is_part_time"]]
        other_aux = [s for s in aux_candidates if not s["is_part_time"]]
        for s in part_time_aux + other_aux:
            s["post"] = s["aux_note"]

    for s in staff_list:
        if s["post"] is None and not s["aux_note"] and s["vip"]:
            p = pick_from(vip_pool)
            if p != "机动":
                s["post"] = p

    for s in staff_list:
        if s["post"] is not None:
            continue
        s["post"] = pick_from(normal_pool)

    for s in staff_list:
        if s["post"] is None:
            s["post"] = "机动"


def run_schedule(roster_df, traffic_df, active_registers, vip_registers, meal_minutes, min_work_before_meal, mode, double_first):
    warnings = []
    staff_list = []

    for idx, row in roster_df.iterrows():
        name = str(row["姓名"]).strip()
        if not name:
            continue
        start_dt, end_dt, dur_h, shift_label = parse_shift(row["班次"])
        explicit_pt = bool(row.get("兼职", False))
        is_part_time = explicit_pt or is_known_part_time_shift(shift_label, dur_h)
        no_meal = is_part_time

        if start_dt.hour < 10:
            shift_group = "早班"
        elif start_dt.hour < 12:
            shift_group = "中班"
        else:
            shift_group = "晚班"

        if not is_part_time and shift_group in {"早班", "晚班"} and abs(dur_h - 8.75) > 0.5:
            warnings.append(
                f"【{name}】归类为{shift_group}全职，但班次 {shift_label} 时长为 {dur_h:.2f}h（常规全职为 8.75h）。"
            )

        vip = bool(row.get("高产会籍", False))
        aux_note = str(row.get("辅助位备注", "") or "").strip()

        staff_list.append({
            "id": idx,
            "name": name,
            "shift": shift_label,
            "shift_group": shift_group,
            "start_dt": start_dt,
            "end_dt": end_dt,
            "dur_h": dur_h,
            "is_part_time": is_part_time,
            "no_meal": no_meal,
            "vip": vip,
            "aux_note": aux_note,
            "post": None,
            "meal_start": None,
            "meal_end": None,
            "meal_done": False,
            "after_post": "",
        })

    staff_list.sort(key=lambda x: (x["start_dt"], x["id"]))
    assign_initial_posts(staff_list, active_registers, vip_registers, double_first=double_first)

    for s in staff_list:
        if "28" in s["aux_note"] and not s["is_part_time"]:
            warnings.append(
                f"辅助位【{s['name']}】（{s['aux_note']}）当前未勾选“兼职”，建议优先安排兼职人员承担 28 号辅助收银。"
            )

    late_starts = [s["start_dt"] for s in staff_list if s["shift_group"] == "晚班"]
    earliest_late_start = min(late_starts) if late_starts else None

    early_ends = [s["end_dt"] for s in staff_list if s["shift_group"] == "早班" and not s["no_meal"]]
    latest_early_end = max(early_ends) if early_ends else None

    sim_start = datetime(2026, 1, 1, 8, 30)
    sim_end = datetime(2026, 1, 1, 22, 0)
    meal_delta = timedelta(minutes=meal_minutes)
    min_work_delta = timedelta(hours=min_work_before_meal)

    slot_stats = []
    cur = sim_start
    while cur < sim_end:
        for s in staff_list:
            if s["meal_start"] is not None and s["meal_end"] is not None and not s["meal_done"]:
                if cur >= s["meal_end"]:
                    s["meal_done"] = True

        on_shift_now = [s for s in staff_list if s["start_dt"] <= cur < s["end_dt"]]
        eating_now = [s for s in on_shift_now if s["meal_start"] is not None and s["meal_start"] <= cur < s["meal_end"]]
        active_now = [s for s in on_shift_now if s not in eating_now]

        replacer_pool = [
            s for s in active_now
            if s["no_meal"] or (s["shift_group"] == "早班" and s["meal_done"])
        ]

        candidates = []
        for s in active_now:
            if s["no_meal"] or s["meal_start"] is not None:
                continue
            if s["shift_group"] == "早班":
                if earliest_late_start is None or cur < earliest_late_start:
                    continue
            if cur < s["start_dt"] + min_work_delta:
                continue
            if cur + meal_delta > s["end_dt"]:
                continue

            urgent = 0
            if s["shift_group"] == "晚班" and latest_early_end is not None:
                if cur + meal_delta >= latest_early_end - timedelta(minutes=15):
                    urgent += 100
                elif cur + meal_delta <= latest_early_end:
                    urgent += 30

            late_has_replacer = 20 if (s["shift_group"] == "晚班" and len(replacer_pool) > 0) else 0
            early_has_late_cover = 15 if (s["shift_group"] == "早班" and any(x["shift_group"] == "晚班" for x in active_now)) else 0
            score = urgent + late_has_replacer + early_has_late_cover
            candidates.append((score, s))

        level, min_keep, max_leave = get_slot_rule(cur, traffic_df, mode)
        allowed_now = min(max_leave, max(0, len(active_now) - min_keep))

        newly_eating = []
        if allowed_now > 0 and candidates:
            candidates.sort(key=lambda x: (-x[0], x[1]["start_dt"], x[1]["id"]))
            chosen = [c[1] for c in candidates[:allowed_now]]
            for s in chosen:
                s["meal_start"] = cur
                s["meal_end"] = cur + meal_delta
                newly_eating.append(s["name"])

        if cur.minute in (0, 30):
            nxt = cur + timedelta(minutes=30)
            slot_stats.append({
                "时段": f"{cur.strftime('%H:%M')}-{nxt.strftime('%H:%M')}",
                "客流": level,
                "最低保留": min_keep,
                "离岗上限": max_leave,
                "在岗人数": len(active_now),
                "用餐中": len(eating_now) + len(newly_eating),
                "本步新去吃": ", ".join(newly_eating) if newly_eating else "-",
            })

        cur += timedelta(minutes=15)

    output_rows = []
    for s in staff_list:
        if s["no_meal"]:
            meal_start_str = "/"
            meal_end_str = "/"
            after_post = "/"
        else:
            if s["meal_start"] is not None and s["meal_end"] is not None:
                meal_start_str = s["meal_start"].strftime("%H:%M")
                meal_end_str = s["meal_end"].strftime("%H:%M")
                after_post = s["post"]
                if s["shift_group"] == "晚班" and latest_early_end is not None and s["meal_end"] > latest_early_end:
                    warnings.append(
                        f"晚班【{s['name']}】（{s['shift']}）预计 {meal_end_str} 吃完，晚于最晚早班下班（{latest_early_end.strftime('%H:%M')}），建议适当提前或增加替饭。"
                    )
            else:
                meal_start_str = "待排"
                meal_end_str = "待排"
                after_post = s["post"]
                warnings.append(
                    f"长班【{s['name']}】（{s['shift']}）未在当前客流/在岗阈值下排入完整 {meal_minutes} 分钟用餐，请检查客流阈值或手动调整。"
                )

        output_rows.append({
            "姓名": s["name"],
            "班别": s["shift_group"],
            "岗位": s["post"],
            "班次": s["shift"],
            "用餐时间": meal_start_str,
            "用餐结束": meal_end_str,
            "餐后岗位": after_post,
            "兼职": "是" if s["is_part_time"] else "否",
            "高产会籍": "是" if s["vip"] else "否",
            "欢迎欢送": "",
            "移位": "",
            "联名卡045": "",
            "卓越话术": "",
            "拦截": "",
            "损失金额": "",
            "MOPR": "",
        })

    return pd.DataFrame(output_rows), pd.DataFrame(slot_stats), warnings


def to_excel_bytes(df: pd.DataFrame) -> bytes:
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="前台每日排岗表--收银")
    return buf.getvalue()


if "traffic_preset_ver" not in st.session_state:
    st.session_state.traffic_preset_ver = 0
    st.session_state.traffic_preset_name = "常规"

st.title("收银排岗与替饭 AI 小助手")
st.caption("修改左侧任意设定（客流档位/最低保留在岗/单次最多离岗/兼职/高产会籍/机台），右侧排岗表与时段换饭统计立即重算")

with st.sidebar:
    st.header("1. 机台与班次规则")
    blocked_text = st.text_input("停用/锁定机台号", value="29, 30, 31, 32")
    blocked_set = set(parse_int_list(blocked_text))
    active_registers = [i for i in range(1, 33) if i not in blocked_set]

    vip_text = st.text_input("高产会籍优先机台（中间通道）", value="11, 13")
    vip_registers = parse_int_list(vip_text)

    double_first = st.checkbox("常规优先开双数台（再补单数台）", value=True)
    meal_minutes = st.number_input("单次用餐时长（分钟）", min_value=15, max_value=90, value=45, step=5)
    min_work_before_meal = st.number_input("上班满几小时后可安排吃饭", min_value=0.5, max_value=6.0, value=2.0, step=0.5)

    st.header("2. 演示快捷场景")
    if st.button("一键切：客流激增（防排队收紧）", use_container_width=True):
        st.session_state.traffic_preset_name = "客流激增（防排队收紧）"
        st.session_state.traffic_preset_ver += 1
        st.rerun()
    if st.button("一键切：客流走低（加快换饭）", use_container_width=True):
        st.session_state.traffic_preset_name = "客流走低（加快换饭）"
        st.session_state.traffic_preset_ver += 1
        st.rerun()
    if st.button("一键切：恢复常规客流", use_container_width=True):
        st.session_state.traffic_preset_name = "常规"
        st.session_state.traffic_preset_ver += 1
        st.rerun()

    mode = st.selectbox(
        "全局放行策略档位",
        ["常规", "偏保守（防排队优先）", "偏宽松（加速轮休）"],
    )

col_left, col_right = st.columns([1.1, 1.4])

with col_left:
    st.subheader("① 当日人员（A-Z）、兼职与高产会籍")
    uploaded_file = st.file_uploader("上传当日班次表（支持 .xlsx / .csv，需含“姓名”、“班次”列）", type=["xlsx", "csv"])
    if uploaded_file is not None:
            if uploaded_file.name.endswith(".csv"):
                raw_df = pd.read_csv(uploaded_file)
            else:
                raw_df = pd.read_excel(uploaded_file)

            raw_df.columns = [str(c).strip() for c in raw_df.columns]

            rename_map = {}
            for col in raw_df.columns:
                if col in {"代号", "人员", "员工", "同事", "名称"} and "姓名" not in raw_df.columns:
                    rename_map[col] = "姓名"
                elif col in {"时间", "班次时间", "时段", "工作时间"} and "班次" not in raw_df.columns:
                    rename_map[col] = "班次"
            if rename_map:
                raw_df = raw_df.rename(columns=rename_map)

            if "姓名" not in raw_df.columns or "班次" not in raw_df.columns:
                st.error(f"上传表格缺少“姓名”或“班次”列。当前识别到的列名为：{list(raw_df.columns)}")
                st.stop()

            if "兼职" not in raw_df.columns:
                type_col = next((c for c in ["用工类型", "性质", "备注", "班别"] if c in raw_df.columns), None)
                if type_col:
                    raw_df["兼职"] = raw_df[type_col].astype(str).str.contains("兼职", na=False)
                else:
                    raw_df["兼职"] = False
            if "高产会籍" not in raw_df.columns:
                raw_df["高产会籍"] = False
            if "辅助位备注" not in raw_df.columns:
                raw_df["辅助位备注"] = ""

            base_roster = raw_df[["姓名", "班次", "兼职", "高产会籍", "辅助位备注"]].copy()

    else:
        base_roster = get_default_roster()

    edited_roster = st.data_editor(
        base_roster,
        key="roster_editor",
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "兼职": st.column_config.CheckboxColumn("兼职（免餐）"),
            "高产会籍": st.column_config.CheckboxColumn("高产会籍"),
            "辅助位备注": st.column_config.TextColumn("辅助位（如28补）"),
        },
        height=300,
    )

    st.subheader("② 时段客流档位与防排队阈值（改完立刻生效）")
    base_traffic = build_default_traffic_df(st.session_state.traffic_preset_name)
    edited_traffic = st.data_editor(
        base_traffic,
        key=f"traffic_editor_{st.session_state.traffic_preset_ver}",
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "客流档位": st.column_config.SelectboxColumn("客流档位", options=["低", "中", "高"]),
            "最低保留在岗": st.column_config.NumberColumn("最低保留在岗", min_value=0, max_value=32, step=1),
            "单次最多离岗": st.column_config.NumberColumn("单次最多离岗", min_value=0, max_value=20, step=1),
        },
        height=260,
    )

with col_right:
    st.subheader("③ 实时自动排岗结果（随左侧设定即时联动）")
    try:
        result_df, stats_df, warnings = run_schedule(
            roster_df=edited_roster,
            traffic_df=edited_traffic,
            active_registers=active_registers,
            vip_registers=vip_registers,
            meal_minutes=int(meal_minutes),
            min_work_before_meal=float(min_work_before_meal),
            mode=mode,
            double_first=double_first,
        )

        c_early = (result_df["班别"] == "早班").sum()
        c_mid = (result_df["班别"] == "中班").sum()
        c_late = (result_df["班别"] == "晚班").sum()
        st.info(
            f"当前场景【{st.session_state.traffic_preset_name} / {mode}】｜ "
            f"早班 {c_early} 人 · 中班 {c_mid} 人 · 晚班 {c_late} 人（合计 {len(result_df)} 人）"
        )

        if warnings:
            with st.expander(f"调度提醒与客流/时间冲突提示（{len(warnings)} 条）", expanded=True):
                for w in warnings:
                    st.warning(w)

        tab_table, tab_slots = st.tabs(["排岗与用餐明细表", "各时段在岗与换饭联动监控"])
        with tab_table:
            final_df = st.data_editor(
                result_df,
                key="result_editor",
                use_container_width=True,
                height=460,
            )
        with tab_slots:
            st.dataframe(stats_df, use_container_width=True, height=460)

        excel_bytes = to_excel_bytes(final_df)
        st.download_button(
            label="导出排岗表 Excel（含日考核栏）",
            data=excel_bytes,
            file_name="前台每日排岗表_收银.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
        )
    except Exception as e:
        st.error(f"排班计算遇到格式或数据问题：{e}")
