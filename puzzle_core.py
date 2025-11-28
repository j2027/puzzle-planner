from typing import Dict, List, Tuple, Optional, Set

# =========================
# 基本设置（尺寸）
# =========================

BOARD_W = 5  # x 方向 0..4
BOARD_H = 8  # y 方向 0..7

# 5 种拼图块的格子数
PIECE_SIZES = [1, 3, 4, 4, 4]
PIECE_LABELS = ["P1", "P3", "P4A", "P4B", "P4C"]


# =========================
# 1. 形状定义（你给的坐标）
# =========================

# 在一个 2*4（左下 (0,0)，右上 (1,3)）方格中的基准形状
PIECE_SHAPES_BASE: Dict[str, List[Tuple[int, int]]] = {
    "P1":  [(0, 0)],
    "P3":  [(0, 0), (0, 1), (1, 0)],
    "P4A": [(0, 0), (0, 1), (1, 1), (1, 2)],
    "P4B": [(0, 0), (0, 1), (0, 2), (1, 1)],
    "P4C": [(0, 0), (0, 1), (0, 2), (0, 3)],
}

# 在 5*8（左下 (0,0)，右上 (4,7)）中的 9 张拼图挖去的格子
PUZZLE_HOLES: Dict[int, List[Tuple[int, int]]] = {
    1: [(2, 3), (2, 4)],
    2: [(1, 0), (2, 2), (3, 4), (4, 6)],
    3: [(1, 1), (1, 3), (1, 4), (1, 6),
        (2, 2), (2, 5),
        (3, 1), (3, 6)],
    4: [(1, 0), (1, 7), (3, 0), (3, 7)],
    5: [(2, 3), (2, 4), (3, 3), (3, 4)],
    6: [(2, 0), (3, 1), (2, 2), (3, 3),
        (2, 4), (3, 5), (2, 6), (3, 7)],
    7: [(1, 3), (1, 4), (3, 3), (3, 4),
        (2, 2), (2, 5)],
    8: [(0, 1), (0, 2), (0, 5), (0, 6)],
    9: [(0, 0), (4, 7),
        (1, 1), (2, 1), (3, 1), (3, 2),
        (1, 6), (2, 6), (3, 6),
        (1, 5)],
    # 10, 11, 12 暂时未知，可以以后补充
}

# 面积信息（格子总数 40 - 挖掉的数量）
PUZZLE_AREAS: Dict[int, Optional[int]] = {}
for pid in range(1, 10):
    holes = PUZZLE_HOLES.get(pid, [])
    PUZZLE_AREAS[pid] = BOARD_W * BOARD_H - len(holes)
# 预留 10, 11, 12
PUZZLE_AREAS[10] = None
PUZZLE_AREAS[11] = None
PUZZLE_AREAS[12] = None


# =========================
# 2. 向量 / 字典 转换工具
# =========================

def labels_to_vector(inv_by_label: Dict[str, int]) -> List[int]:
    return [inv_by_label.get(label, 0) for label in PIECE_LABELS]


def vector_to_labels(vec: List[int]) -> Dict[str, int]:
    return {label: vec[i] for i, label in enumerate(PIECE_LABELS)}


# =========================
# 3. （老功能）仅按面积算所有块数组合
# =========================

def enumerate_combos_for_area(area: int,
                              piece_sizes: List[int] = PIECE_SIZES
                              ) -> List[Tuple[int, int, int, int, int]]:
    """
    只按面积约束：1*n1 + 3*n2 + 4*n3 + 4*n4 + 4*n5 = area
    不考虑形状。
    """
    res = []
    s1, s3, s4a, s4b, s4c = piece_sizes

    for c1 in range(0, area // s1 + 1):
        rem1 = area - s1 * c1
        for c2 in range(0, rem1 // s3 + 1):
            rem2 = rem1 - s3 * c2
            if rem2 % 4 != 0:
                continue
            k = rem2 // 4
            for c3 in range(0, k + 1):
                for c4 in range(0, k - c3 + 1):
                    c5 = k - c3 - c4
                    res.append((c1, c2, c3, c4, c5))
    return res


def precompute_all_puzzle_combos_area_only(
        puzzle_areas: Dict[int, Optional[int]]
) -> Dict[int, List[Tuple[int, int, int, int, int]]]:
    combos_per_puzzle: Dict[int, List[Tuple[int, int, int, int, int]]] = {}
    for idx, area in puzzle_areas.items():
        if area is None:
            continue
        combos_per_puzzle[idx] = enumerate_combos_for_area(area)
    return combos_per_puzzle


# =========================
# 4. 形状相关：旋转、平移、生成所有放置
# =========================
# 在几何铺图时的块类型优先级：先 4 格块，再 3 格块，最后 1 格块
PREFERRED_ORDER = ["P4A", "P4B", "P4C", "P3", "P1"]
PIECE_PRIORITY_SCORE = {  # 数字越小优先级越高
    "P4A": 0,
    "P4B": 0,
    "P4C": 0,
    "P3":  1,
    "P1":  2,
}
def normalize_shape(shape: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
    """把形状平移到左下角为 (0,0)，并按坐标排序，用于去重。"""
    min_x = min(x for x, _ in shape)
    min_y = min(y for _, y in shape)
    norm = sorted((x - min_x, y - min_y) for x, y in shape)
    return norm


def rotate90(shape: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
    """围绕原点逆时针旋转 90 度，然后不归一化。"""
    return [(-y, x) for x, y in shape]


def generate_orientations(base_shape: List[Tuple[int, int]]) -> List[List[Tuple[int, int]]]:
    """
    对一个基准形状生成 0/90/180/270 度旋转后所有不同的形状（归一化去重）。
    """
    seen: Set[Tuple[Tuple[int, int], ...]] = set()
    ori_list: List[List[Tuple[int, int]]] = []
    cur = base_shape
    for _ in range(4):
        norm = normalize_shape(cur)
        key = tuple(norm)
        if key not in seen:
            seen.add(key)
            ori_list.append(norm)
        cur = rotate90(cur)
    return ori_list


def board_index(x: int, y: int) -> int:
    """把 (x,y) 转成一维下标，方便 exact cover 算法使用。"""
    return x * BOARD_H + y


def generate_piece_placements_for_puzzle(
    puzzle_id: int,
    piece_shapes_base: Dict[str, List[Tuple[int, int]]] = PIECE_SHAPES_BASE,
    puzzle_holes: Dict[int, List[Tuple[int, int]]] = PUZZLE_HOLES,
) -> List[Dict]:
    """
    对于某一张拼图（给定挖孔），生成所有合法放置：
    - 允许 0/90/180/270 旋转
    - 不能覆盖到挖掉的格子
    - 不能出界
    - ★ 按 PREFERRED_ORDER 顺序生成（先 P4，再 P3，再 P1）
    返回列表，每个元素是：
      {
        "piece_type": str,
        "cells": [cell_index, ...]
      }
    """
    holes = set(puzzle_holes.get(puzzle_id, []))
    placements: List[Dict] = []

    # 关键：这里不再用 PIECE_LABELS 的顺序，而是用 PREFERRED_ORDER
    for label in PREFERRED_ORDER:
        base_shape = piece_shapes_base[label]
        orientations = generate_orientations(base_shape)

        for shape in orientations:
            max_x = max(x for x, _ in shape)
            max_y = max(y for _, y in shape)
            for dx in range(0, BOARD_W - max_x):
                for dy in range(0, BOARD_H - max_y):
                    cells = []
                    ok = True
                    for x, y in shape:
                        bx, by = x + dx, y + dy
                        if (bx, by) in holes:
                            ok = False
                            break
                        cells.append(board_index(bx, by))
                    if not ok:
                        continue
                    placements.append({
                        "piece_type": label,
                        "cells": cells,
                    })

    return placements



# =========================
# 5. exact cover：用形状真正“铺满”一张拼图
# =========================

def find_tilings_for_puzzle(
    puzzle_id: int,
    max_solutions: int = 1,
) -> List[Dict]:
    """
    用 exact cover / 回溯算法找到这张拼图的铺法（按形状）。
    相比旧版，唯一关键变化：
    - 在每一步为某个 cell 选择候选放置时，按 PIECE_PRIORITY_SCORE 排序，
      让 4 格块优先被尝试。
    """
    holes = set(PUZZLE_HOLES.get(puzzle_id, []))
    needed_cells: List[int] = []
    for x in range(BOARD_W):
        for y in range(BOARD_H):
            if (x, y) in holes:
                continue
            needed_cells.append(board_index(x, y))

    needed_cells_set = set(needed_cells)
    all_placements = generate_piece_placements_for_puzzle(puzzle_id)

    cell_to_placements: Dict[int, List[int]] = {c: [] for c in needed_cells}
    for idx, pl in enumerate(all_placements):
        for c in pl["cells"]:
            if c in cell_to_placements:
                cell_to_placements[c].append(idx)

    solutions: List[Dict] = []
    used_cells: Set[int] = set()
    chosen_placements_idx: List[int] = []

    def choose_cell() -> Optional[int]:
        remaining = list(needed_cells_set - used_cells)
        if not remaining:
            return None
        best_cell = None
        best_len = None
        for c in remaining:
            cand = [p for p in cell_to_placements[c]
                    if all(cc not in used_cells for cc in all_placements[p]["cells"])]
            l = len(cand)
            if l == 0:
                return c
            if best_cell is None or l < best_len:
                best_cell = c
                best_len = l
        return best_cell

    def backtrack():
        if len(solutions) >= max_solutions:
            return

        c = choose_cell()
        if c is None:
            placement_list = [all_placements[i] for i in chosen_placements_idx]
            counts = {label: 0 for label in PIECE_LABELS}
            for pl in placement_list:
                counts[pl["piece_type"]] += 1
            solutions.append({
                "placements": placement_list,
                "piece_counts": counts,
            })
            return

        # 原来这里 candidate_indices 不排序，现在我们按块类型优先级排序
        candidate_indices = [idx for idx in cell_to_placements[c]
                             if all(cc not in used_cells for cc in all_placements[idx]["cells"])]
        if not candidate_indices:
            return

        # 关键：优先尝试 P4A/P4B/P4C，再 P3，再 P1
        candidate_indices.sort(
            key=lambda i: PIECE_PRIORITY_SCORE[all_placements[i]["piece_type"]]
        )

        for idx in candidate_indices:
            pl = all_placements[idx]
            if any(cc in used_cells for cc in pl["cells"]):
                continue

            chosen_placements_idx.append(idx)
            used_cells.update(pl["cells"])

            backtrack()

            for cc in pl["cells"]:
                used_cells.discard(cc)
            chosen_placements_idx.pop()

            if len(solutions) >= max_solutions:
                return

    backtrack()
    return solutions



def enumerate_geometric_combos_for_puzzle(
    puzzle_id: int,
    max_tilings: int = 1000,
) -> Set[Tuple[int, int, int, int, int]]:
    """
    利用形状信息，真正铺这张拼图，收集所有出现过的块数组合 (n1,...,n5)。
    """
    tilings = find_tilings_for_puzzle(puzzle_id, max_solutions=max_tilings)
    combos: Set[Tuple[int, int, int, int, int]] = set()
    for sol in tilings:
        counts = sol["piece_counts"]
        combo = tuple(counts[label] for label in PIECE_LABELS)
        combos.add(combo)
    return combos


# =========================
# 6. 资源规划（暂时仍按面积组合）
# =========================
def combo_preference_score(
    combo: Tuple[int, int, int, int, int],
    remaining_vec: List[int],
    initial_vec: List[int],
) -> float:
    """
    给一个组合 (n1,n2,n3,n4,n5) 打一个分数，用于排序：
    - 鼓励使用 P4A/P4B/P4C（索引 2,3,4），且越“富裕”的 4 格块越优先用
    - 惩罚使用 P1（索引 0）和 P3（索引 1）

    分数越大，越优先尝试。
    """
    # indices: 0=P1, 1=P3, 2=P4A, 3=P4B, 4=P4C
    score = 0.0

    # 1) 对三种四格块，根据“当前剩余 / 初始总量”的比例来衡量富裕程度
    for i in (2, 3, 4):
        use_cnt = combo[i]
        if use_cnt == 0:
            continue
        init = initial_vec[i]
        if init > 0:
            abundance = remaining_vec[i] / init  # 0~1 左右，越大说明越富裕
        else:
            abundance = 0.0
        # 基础奖励 1.0 + 富裕程度的加成（权重可调）
        score += use_cnt * (1.0 + 2.0 * abundance)

    # 2) 惩罚 P1 / P3：希望能少用
    score -= combo[0] * 2.0   # P1 惩罚大一点
    score -= combo[1] * 1.0   # P3 惩罚小一点

    return score

def plan_segment_with_inventory(
    inventory_vec: List[int],
    combos_per_puzzle: Dict[int, List[Tuple[int, int, int, int, int]]],
    start_idx: int,
    end_idx: int,
    max_solutions: int = 5,
):
    """
    在给定库存 inventory_vec（向量形式），尝试找到第 start_idx 到 end_idx
    的拼图方案组合，使得所有拼图使用的块数之和不超过库存。

    与旧版本的区别：
    - 对于每一张拼图，我们不再“随便遍历组合”，而是：
      * 先过滤：在当前 remaining_vec 下可行的组合（不超库存）
      * 再按 combo_preference_score 排序，优先用 P4 系、少用 P1/P3
    """
    puzzles = list(range(start_idx, end_idx + 1))
    for p in puzzles:
        if p not in combos_per_puzzle:
            raise ValueError(f"Puzzle {p} 的面积未知或尚未有组合，请先添加后再规划。")

    solutions = []
    piece_indices = range(len(PIECE_LABELS))

    # 记录初始库存，用于计算“富裕程度”
    initial_vec = inventory_vec[:]

    def backtrack(pos: int, remaining: List[int], current_plan: Dict[int, Tuple[int, int, int, int, int]]):
        if len(solutions) >= max_solutions:
            return

        # 所有拼图都安排完了
        if pos == len(puzzles):
            solutions.append((current_plan.copy(), remaining.copy()))
            return

        puzzle_id = puzzles[pos]
        all_combos = combos_per_puzzle[puzzle_id]

        # 先筛出在当前库存 remaining 下可行的组合
        feasible_combos = []
        for combo in all_combos:
            feasible = True
            for i in piece_indices:
                if combo[i] > remaining[i]:
                    feasible = False
                    break
            if not feasible:
                continue
            feasible_combos.append(combo)

        if not feasible_combos:
            # 当前这张拼图在此路径下无可行组合，回溯
            return

        # 按偏好打分排序：分数高的组合优先尝试
        feasible_combos.sort(
            key=lambda c: combo_preference_score(c, remaining, initial_vec),
            reverse=True,
        )

        for combo in feasible_combos:
            new_remaining = remaining.copy()
            for i in piece_indices:
                new_remaining[i] -= combo[i]

            current_plan[puzzle_id] = combo
            backtrack(pos + 1, new_remaining, current_plan)
            del current_plan[puzzle_id]

            if len(solutions) >= max_solutions:
                return

    backtrack(0, inventory_vec[:], {})
    return solutions



def plan_with_fallback(
    inventory_by_label: Dict[str, int],
    start_idx: int,
    end_idx: int,
    puzzle_areas: Dict[int, Optional[int]] = PUZZLE_AREAS,
    max_solutions: int = 5,
    use_geometric_combos: bool = False,
):
    """
    资源规划主接口：
    - use_geometric_combos=False：只看面积的组合（快）
    - use_geometric_combos=True：先用形状真正铺一遍，拿到几何可行的组合（慢但真实）

    这版与旧版的差异：
    - 内部调用的 plan_segment_with_inventory 已经带有“优先用 P4 的偏好”。
    """
    # 1) 根据是否使用几何信息，准备每张拼图的组合集
    if use_geometric_combos:
        combos_per_puzzle: Dict[int, List[Tuple[int, int, int, int, int]]] = {}
        for pid in range(start_idx, end_idx + 1):
            area = puzzle_areas.get(pid)
            if area is None:
                continue
            combos = list(enumerate_geometric_combos_for_puzzle(pid))
            combos_per_puzzle[pid] = combos
    else:
        combos_per_puzzle = precompute_all_puzzle_combos_area_only(puzzle_areas)

    # 2) 初始库存向量
    inventory_vec = labels_to_vector(inventory_by_label)

    # 起始拼图面积未知，直接报错
    if puzzle_areas.get(start_idx) is None:
        raise ValueError(f"起始拼图 {start_idx} 的面积未知，无法规划。")

    final_end = None
    final_solutions = []

    # 3) 从 end_idx 往前尝试，寻找最长能拼到的 y'
    for y in range(end_idx, start_idx - 1, -1):
        unknown_found = any(puzzle_areas.get(pid) is None for pid in range(start_idx, y + 1))
        if unknown_found:
            continue

        sols = plan_segment_with_inventory(
            inventory_vec,
            combos_per_puzzle,
            start_idx,
            y,
            max_solutions=max_solutions,
        )
        if sols:
            final_end = y
            final_solutions = sols
            break

    # 4) 输出结果
    if final_end is None:
        print("拼图数量不够1张，请积攒")
        return

    if final_end < end_idx:
        print(f"拼图数量不够，只可以拼第{start_idx}张到第{final_end}张")
    else:
        print(f"可以拼第{start_idx}张到第{end_idx}张")

    # 5) 输出具体方案（与原版一样）
    for idx, (plan_dict, remaining_vec) in enumerate(final_solutions, start=1):
        print(f"\n===== 方案 {idx} =====")
        for pid in sorted(plan_dict.keys()):
            combo = plan_dict[pid]
            combo_dict = vector_to_labels(list(combo))
            print(f"第{pid}张拼图：{combo_dict}")

        leftover = vector_to_labels(remaining_vec)
        print(f"剩余拼图块：{leftover}")



# =========================
# 7. 维护未知拼图面积的接口
# =========================

def add_or_update_puzzle_area(
    puzzle_id: int,
    area: int,
    puzzle_areas: Dict[int, Optional[int]] = PUZZLE_AREAS,
):
    puzzle_areas[puzzle_id] = area


if __name__ == "__main__":
    # 简单自测（可留可删）
    my_inventory = {
        "P1": 10,
        "P3": 30,
        "P4A": 20,
        "P4B": 20,
        "P4C": 20,
    }

    plan_with_fallback(
        inventory_by_label=my_inventory,
        start_idx=1,
        end_idx=9,
        max_solutions=1,
        use_geometric_combos=True,
    )
