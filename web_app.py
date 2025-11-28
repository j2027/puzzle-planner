# web_app.py
import io
import sys
import streamlit as st

from puzzle_core import plan_with_fallback, PIECE_LABELS

st.set_page_config(page_title="拼图资源规划工具", layout="centered")

st.title("🧩 拼图资源规划小工具")

st.markdown("""
在这里输入你当前的拼图块库存和想要拼的关卡区间，点击“开始规划”即可。

- 块类型顺序固定为：`P1, P3, P4A, P4B, P4C`
- 可以选择是否 **严格考虑形状几何**（几何模式）。
    - 关掉几何模式：只按格数和库存算（快、理想化）。
    - 打开几何模式：真正按 5×8 形状去铺（慢一点，但更接近真实拼图）。
""")

st.subheader("1️⃣ 输入库存")

cols = st.columns(5)
inventory = {}
default_values = {
    "P1": 10,
    "P3": 30,
    "P4A": 20,
    "P4B": 20,
    "P4C": 20,
}
for i, label in enumerate(PIECE_LABELS):
    with cols[i]:
        inventory[label] = st.number_input(
            label,
            min_value=0,
            value=default_values.get(label, 0),
            step=1,
        )

st.subheader("2️⃣ 选择关卡区间")

c1, c2 = st.columns(2)
with c1:
    start_idx = st.number_input("起始关卡 x", min_value=1, max_value=12, value=1, step=1)
with c2:
    end_idx = st.number_input("终止关卡 y", min_value=1, max_value=12, value=9, step=1)

if start_idx > end_idx:
    st.error("起始关卡 x 不能大于终止关卡 y")
    st.stop()

st.subheader("3️⃣ 高级选项")

c3, c4 = st.columns(2)
with c3:
    use_geo = st.checkbox("严格考虑形状几何（几何模式）", value=True)
with c4:
    max_solutions = st.number_input("最多输出方案数", min_value=1, max_value=10, value=3, step=1)

st.markdown("---")

if st.button("🚀 开始规划"):
    st.write("计算中，请稍等……")

    # 因为 plan_with_fallback 目前是用 print 输出的，为了不大改你的核心代码，
    # 这里简单地“劫持标准输出”，把打印的内容收集成字符串，再在页面显示。
    buf = io.StringIO()
    old_stdout = sys.stdout
    sys.stdout = buf
    try:
        plan_with_fallback(
            inventory_by_label={k: int(v) for k, v in inventory.items()},
            start_idx=int(start_idx),
            end_idx=int(end_idx),
            max_solutions=int(max_solutions),
            use_geometric_combos=use_geo,
        )
    except Exception as e:
        # 恢复 stdout 再报错
        sys.stdout = old_stdout
        st.error(f"运行时出错：{e}")
    else:
        sys.stdout = old_stdout
        output = buf.getvalue()
        st.subheader("📊 规划结果")
        st.text(output)
