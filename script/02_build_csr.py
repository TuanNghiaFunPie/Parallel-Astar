import osmnx as ox
import networkx as nx
import numpy as np
import os

# ------------------------------------------------------------
# 0. Chuẩn bị thư mục
# ------------------------------------------------------------
data_dir = 'data'
if not os.path.exists(data_dir):
    os.makedirs(data_dir)

graphml_path = os.path.join(data_dir, 'hanoi_hoankiem_badinh.graphml')

# ------------------------------------------------------------
# 1. Đọc đồ thị từ file (MultiDiGraph, có hướng)
# ------------------------------------------------------------
print("Đọc đồ thị từ file .graphml ...")
G_directed = ox.load_graphml(graphml_path)

# ------------------------------------------------------------
# 2. Giữ nguyên đồ thị có hướng (MultiDiGraph) để tránh mất thông tin đường một chiều
# ------------------------------------------------------------
print("Đảm bảo đồ thị có thuộc tính crs ...")

G_directed_clean = G_directed

# Đảm bảo đồ thị có thuộc tính 'crs' (hệ tọa độ gốc lat/lon)
if 'crs' not in G_directed_clean.graph:
    G_directed_clean.graph['crs'] = 'epsg:4326'

print(f"Đồ thị có hướng: {G_directed_clean.number_of_nodes()} nút, {G_directed_clean.number_of_edges()} cạnh")

# ------------------------------------------------------------
# 3. Ánh xạ ID nút OSM → chỉ số 0..V-1
# ------------------------------------------------------------
nodes = list(G_directed_clean.nodes())
node_to_idx = {node: i for i, node in enumerate(nodes)}
V = len(nodes)
print(f"Tổng số nút (V) = {V}")

# ------------------------------------------------------------
# 4. Chiếu sang hệ mét (UTM) để lấy tọa độ (x,y) theo mét
# ------------------------------------------------------------
print("Chiếu đồ thị sang hệ mét ...")
G_proj = ox.project_graph(G_directed_clean)

coords = np.zeros((V, 2), dtype=np.float32)
for node, data in G_proj.nodes(data=True):
    idx = node_to_idx[node]
    coords[idx, 0] = data['x']
    coords[idx, 1] = data['y']

# ------------------------------------------------------------
# 5. Xây dựng danh sách kề với trọng số length (mét)
#    Dùng đồ thị gốc G_directed_clean (có hướng) để lấy cạnh
# ------------------------------------------------------------
adj = {i: {} for i in range(V)}
# Duyệt tất cả cạnh (u,v) kèm dữ liệu
for u, v, data in G_directed_clean.edges(data=True):
    ui = node_to_idx[u]
    vi = node_to_idx[v]
    length = data.get('length', 1.0)
    # Vì đồ thị có hướng, chỉ thêm chiều từ ui -> vi.
    # Nếu có cạnh song song, lấy cạnh ngắn nhất.
    if vi not in adj[ui] or length < adj[ui][vi]:
        adj[ui][vi] = length

# ------------------------------------------------------------
# 6. Tạo mảng CSR (Compressed Sparse Row)
# ------------------------------------------------------------
row_ptr = [0]
col_index = []
data_arr = []

for i in range(V):
    neighbors = adj[i]
    # Sắp xếp theo chỉ số nút đích tăng dần
    sorted_nbrs = sorted(neighbors.items(), key=lambda x: x[0])
    for nbr, w in sorted_nbrs:
        col_index.append(nbr)
        data_arr.append(w)
    row_ptr.append(len(col_index))

row_ptr = np.array(row_ptr, dtype=np.int32)
col_index = np.array(col_index, dtype=np.int32)
data_arr = np.array(data_arr, dtype=np.float32)

E = len(data_arr)
print(f"Số cạnh CSR = {E}")
print(f"Kích thước row_ptr: {row_ptr.shape}, col_index: {col_index.shape}, data: {data_arr.shape}")

# ------------------------------------------------------------
# 7. Lưu dữ liệu ra file .npz và .txt
# ------------------------------------------------------------
np.savez_compressed(os.path.join(data_dir, 'graph_csr.npz'),
                    row_ptr=row_ptr,
                    col_index=col_index,
                    data=data_arr,
                    coords=coords,
                    V=V,
                    E=E)
print("Đã lưu graph_csr.npz")

# (Tùy chọn) file text cho CUDA
np.savetxt(os.path.join(data_dir, 'row_ptr.txt'), row_ptr, fmt='%d')
np.savetxt(os.path.join(data_dir, 'col_index.txt'), col_index, fmt='%d')
np.savetxt(os.path.join(data_dir, 'data.txt'), data_arr, fmt='%.6f')
np.savetxt(os.path.join(data_dir, 'coords.txt'), coords, fmt='%.6f')
print("Đã lưu các file text.")