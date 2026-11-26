import numpy as np
import heapq
import time
import os

DATA_DIR = 'data'                     # thư mục chứa các file .txt
NUM_RUNS = 10
SCAL_TRIALS = 3
BATCH_SIZES = [1, 10]                 # chỉ có 10 query nên batch tối đa là 10

# ------------------------------------------------------------
# Đọc dữ liệu từ các file text
# ------------------------------------------------------------
row_ptr = np.loadtxt(os.path.join(DATA_DIR, 'row_ptr.txt'), dtype=np.int32)
col_index = np.loadtxt(os.path.join(DATA_DIR, 'col_index.txt'), dtype=np.int32)
edge_weight = np.loadtxt(os.path.join(DATA_DIR, 'data.txt'), dtype=np.float32)
V = len(row_ptr) - 1
E = len(col_index)

# Đọc tọa độ (mỗi dòng 2 số)
coords_flat = np.loadtxt(os.path.join(DATA_DIR, 'coords.txt'), dtype=np.float32)
coords = coords_flat.reshape(V, 2)

# Đọc queries (mỗi dòng 2 số)
queries_flat = np.loadtxt(os.path.join(DATA_DIR, 'queries_10.txt'), dtype=np.int32)
if queries_flat.ndim == 1:
    queries_flat = queries_flat.reshape(-1, 2)
numQ = len(queries_flat)
queries = queries_flat.flatten()      # dạng mảng 1 chiều như trong C++

print(f"Graph: {V} nodes, {E} edges")
print(f"Queries: {numQ} | Runs: {NUM_RUNS}\n")

# ------------------------------------------------------------
# Hàm A* tuần tự (giống C++)
# ------------------------------------------------------------
def astarCPU(start, goal):
    g_score = np.full(V, np.inf, dtype=np.float32)
    parent = np.full(V, -1, dtype=np.int32)
    closed = np.full(V, False, dtype=bool)
    g_score[start] = 0.0

    goal_x, goal_y = coords[goal]
    def heuristic(u):
        dx = coords[u, 0] - goal_x
        dy = coords[u, 1] - goal_y
        return np.sqrt(dx*dx + dy*dy)

    open_set = [(heuristic(start), start)]
    expanded = 0
    max_queue = 0

    while open_set:
        max_queue = max(max_queue, len(open_set))
        f_curr, curr = heapq.heappop(open_set)
        if closed[curr]:
            continue
        closed[curr] = True
        expanded += 1

        if curr == goal:
            # đếm độ dài đường đi
            path_len = 0
            n = goal
            while parent[n] != -1:
                path_len += 1
                n = parent[n]
            return g_score[goal], path_len, expanded, max_queue

        g_cur = g_score[curr]
        for i in range(row_ptr[curr], row_ptr[curr+1]):
            nbr = col_index[i]
            w = edge_weight[i]
            tentative = g_cur + w
            if tentative < g_score[nbr]:
                g_score[nbr] = tentative
                parent[nbr] = curr
                heapq.heappush(open_set, (tentative + heuristic(nbr), nbr))

    return np.inf, 0, expanded, max_queue

# ------------------------------------------------------------
# Chạy lặp và thu thập số liệu
# ------------------------------------------------------------
totalTimes = []
qTimes = [[0.0] * numQ for _ in range(NUM_RUNS)]
qCost  = [[0.0] * numQ for _ in range(NUM_RUNS)]
qPath  = [[0]   * numQ for _ in range(NUM_RUNS)]
qExp   = [[0]   * numQ for _ in range(NUM_RUNS)]
qMaxQ  = [[0]   * numQ for _ in range(NUM_RUNS)]

print(f"Chạy tuần tự {NUM_RUNS} lần trung bình...")
for run in range(NUM_RUNS):
    start_run = time.time()
    for i in range(numQ):
        s = queries[2 * i]
        g = queries[2 * i + 1]
        t0 = time.time()
        cost, pl, exp, mq = astarCPU(s, g)
        t1 = time.time()
        ms = (t1 - t0) * 1000.0
        qTimes[run][i] = ms
        qCost[run][i] = cost
        qPath[run][i] = pl
        qExp[run][i]  = exp
        qMaxQ[run][i] = mq
    end_run = time.time()
    run_ms = (end_run - start_run) * 1000.0
    totalTimes.append(run_ms)
    print(f"Lần {run+1}/{NUM_RUNS}: {run_ms} ms")

# ------------------------------------------------------------
# Tính trung bình
# ------------------------------------------------------------
avg_total = sum(totalTimes) / NUM_RUNS
print("\n=== KẾT QUẢ TRUNG BÌNH ===")
print(f"Thời gian tổng trung bình: {avg_total} ms")
print(f"Throughput: {(numQ / (avg_total / 1000.0)):.3f} queries/s")

# ------------------------------------------------------------
# In 10 query đầu tiên
# ------------------------------------------------------------
print("\n10 query đầu tiên:")
print(f"{'Q':<4} {'Cost':<10} {'Path':<10} {'Expanded':<12} {'MaxQ':<10} {'Time(ms)':<12}")
print("-" * 60)
for i in range(numQ):
    avgC = sum(qCost[r][i] for r in range(NUM_RUNS)) / NUM_RUNS
    avgT = sum(qTimes[r][i] for r in range(NUM_RUNS)) / NUM_RUNS
    avgP = sum(qPath[r][i] for r in range(NUM_RUNS)) / NUM_RUNS
    avgE = sum(qExp[r][i]  for r in range(NUM_RUNS)) / NUM_RUNS
    avgM = sum(qMaxQ[r][i] for r in range(NUM_RUNS)) / NUM_RUNS
    print(f"Q{i+1:<3} {avgC:>10.1f} {avgP:>10.1f} {avgE:>12.1f} {avgM:>10.1f} {avgT:>12.1f}")

# ------------------------------------------------------------
# Scalability
# ------------------------------------------------------------
print("\n=== KHẢ NĂNG MỞ RỘNG ===")
for bs in BATCH_SIZES:
    if bs > numQ:
        continue
    total_bs = 0.0
    for t in range(SCAL_TRIALS):
        start_bs = time.time()
        for i in range(bs):
            s = queries[2 * i]
            g = queries[2 * i + 1]
            astarCPU(s, g)
        end_bs = time.time()
        total_bs += (end_bs - start_bs) * 1000.0
    avg_bs = total_bs / SCAL_TRIALS
    print(f"  {bs:4d} queries: {avg_bs:.1f} ms  (throughput: {(bs / (avg_bs / 1000.0)):.1f} q/s)")