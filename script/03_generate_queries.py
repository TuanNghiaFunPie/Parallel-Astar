import numpy as np
import os
import osmnx as ox
from pyproj import Transformer

# ------------------------------------------------------------
# Hàm tương thích chuyển đồ thị có hướng → vô hướng
# ------------------------------------------------------------
def get_undirected_safe(G):
    try:
        return ox.utils_graph.get_undirected(G)
    except AttributeError:
        pass
    try:
        return ox.utils.get_undirected(G)
    except AttributeError:
        pass
    G_undir = G.to_undirected()
    G_undir.graph.update(G.graph)          # giữ crs
    return G_undir

# ------------------------------------------------------------
# Thiết lập
# ------------------------------------------------------------
DATA_DIR = 'data'
GRAPHML_PATH = os.path.join(DATA_DIR, 'hanoi_hoankiem_badinh.graphml')

if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

# ------------------------------------------------------------
# 1. Xóa file 1000 queries cũ (nếu có)
# ------------------------------------------------------------
old_1000_file = os.path.join(DATA_DIR, 'queries_1000.txt')
if os.path.exists(old_1000_file):
    os.remove(old_1000_file)
    print(f"Đã xóa file cũ: {old_1000_file}")

# Cũng xóa file OSM cũ nếu tồn tại
old_1000_osm = os.path.join(DATA_DIR, 'queries_1000_osm.txt')
if os.path.exists(old_1000_osm):
    os.remove(old_1000_osm)

# ------------------------------------------------------------
# 2. Lấy số nút V và tọa độ (UTM) từ file CSR
# ------------------------------------------------------------
graph = np.load(os.path.join(DATA_DIR, 'graph_csr.npz'))
V = int(graph['V'])
coords_utm = graph['coords']      # shape (V, 2) – tọa độ mét UTM
graph.close()
print(f"Đồ thị có {V} nút (tất cả đều nằm trong khu vực Hoàn Kiếm - Ba Đình + buffer)")

# ------------------------------------------------------------
# 3. Định nghĩa 10 cặp địa danh (lat, lon) cố định
# ------------------------------------------------------------
landmarks = [
    (21.0285, 105.8523, 21.0368, 105.8347),  # Q1: Hồ Hoàn Kiếm -> Lăng Chủ tịch
    (21.0245, 105.8576, 21.0358, 105.8335),  # Q2: Nhà hát Lớn -> Chùa Một Cột
    (21.0304, 105.8523, 21.0358, 105.8423),  # Q3: Đền Ngọc Sơn -> Hoàng thành
    (21.0375, 105.8517, 21.0375, 105.8347),  # Q4: Ô Quan Chưởng -> Quảng trường Ba Đình
    (21.0392, 105.8504, 21.0384, 105.8339),  # Q5: Chợ Đồng Xuân -> Phủ Chủ tịch
    (21.0288, 105.8490, 21.0392, 105.8404),  # Q6: Nhà thờ Lớn -> Bắc Môn
    (21.0305, 105.8530, 21.0358, 105.8327),  # Q7: Múa rối -> Bảo tàng HCM
    (21.0253, 105.8529, 21.0326, 105.8404),  # Q8: Tràng Tiền -> Cột cờ
    (21.0285, 105.8523, 21.0326, 105.8398),  # Q9: Hồ Hoàn Kiếm -> Bảo tàng LSQS
    (21.0366, 105.8494, 21.0285, 105.8355)   # Q10: Hàng Mã -> Văn Miếu
]

# ------------------------------------------------------------
# 4. Chuyển lat/lon → UTM (EPSG:32648 cho khu vực Hà Nội)
# ------------------------------------------------------------
transformer = Transformer.from_crs('epsg:4326', 'epsg:32648', always_xy=True)

def find_nearest_node_utm(x_utm, y_utm, coords_utm):
    diff = coords_utm - np.array([x_utm, y_utm])
    distances = np.sum(diff**2, axis=1)
    return int(np.argmin(distances))

queries_10 = np.empty((10, 2), dtype=np.int32)
for i, (lat_s, lon_s, lat_g, lon_g) in enumerate(landmarks):
    x_s, y_s = transformer.transform(lon_s, lat_s)
    x_g, y_g = transformer.transform(lon_g, lat_g)
    s_idx = find_nearest_node_utm(x_s, y_s, coords_utm)
    g_idx = find_nearest_node_utm(x_g, y_g, coords_utm)
    queries_10[i, 0] = s_idx
    queries_10[i, 1] = g_idx
    print(f"Q{i+1}: start={s_idx}, goal={g_idx}")

# ------------------------------------------------------------
# 5. Sinh ngẫu nhiên 1000 query MỚI (start != goal)
# ------------------------------------------------------------
print("Sinh ngẫu nhiên 1000 query mới (trong khu vực đã tải)...")
rng = np.random.default_rng(42)
queries_1000 = []
while len(queries_1000) < 1000:
    s = rng.integers(0, V)
    g = rng.integers(0, V)
    if s != g:
        queries_1000.append((s, g))
queries_1000 = np.array(queries_1000, dtype=np.int32)
print(f"Đã sinh {len(queries_1000)} query.")

# ------------------------------------------------------------
# 6. Lấy danh sách OSM ID theo thứ tự CSR (để tạo file OSM cho visualization)
# ------------------------------------------------------------
if os.path.exists(GRAPHML_PATH):
    G_directed = ox.load_graphml(GRAPHML_PATH)
    G_undir = get_undirected_safe(G_directed)
    nodes_ordered = list(G_undir.nodes())   # thứ tự này khớp với CSR
else:
    nodes_ordered = None
    print("Cảnh báo: Không tìm thấy graphml, sẽ không tạo file OSM ID.")

# ------------------------------------------------------------
# 7. Lưu tất cả file (ghi đè)
# ------------------------------------------------------------
# Ghi queries_10.txt
with open(os.path.join(DATA_DIR, 'queries_10.txt'), 'w') as f:
    for s, g in queries_10:
        f.write(f"{s} {g}\n")

# Ghi queries_1000.txt (file mới)
with open(os.path.join(DATA_DIR, 'queries_1000.txt'), 'w') as f:
    for s, g in queries_1000:
        f.write(f"{s} {g}\n")

# Ghi queries_10_osm.txt (cho visualization)
if nodes_ordered:
    with open(os.path.join(DATA_DIR, 'queries_10_osm.txt'), 'w') as f:
        for s_idx, g_idx in queries_10:
            start_osm = nodes_ordered[s_idx]
            goal_osm  = nodes_ordered[g_idx]
            f.write(f"{start_osm} {goal_osm}\n")

# Ghi queries_1000_osm.txt (cho visualization) – file mới
if nodes_ordered:
    with open(os.path.join(DATA_DIR, 'queries_1000_osm.txt'), 'w') as f:
        for s_idx, g_idx in queries_1000:
            start_osm = nodes_ordered[s_idx]
            goal_osm  = nodes_ordered[g_idx]
            f.write(f"{start_osm} {goal_osm}\n")

# Lưu .npz và queries.txt cho benchmark (dùng 1000 query)
np.savez_compressed(os.path.join(DATA_DIR, 'queries.npz'),
                    queries=queries_1000,
                    num_queries=1000)

with open(os.path.join(DATA_DIR, 'queries.txt'), 'w') as f:
    for s, g in queries_1000:
        f.write(f"{s} {g}\n")

print("\nĐã lưu tất cả file:")
print(" - queries_10.txt, queries_1000.txt, queries.txt")
print(" - queries.npz")
if nodes_ordered:
    print(" - queries_10_osm.txt, queries_1000_osm.txt (dùng cho visualization)")
print("Hoàn tất! 1000 query mới đã sẵn sàng.")