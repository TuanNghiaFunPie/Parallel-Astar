import osmnx as ox
import networkx as nx
import os
from shapely.geometry import Polygon, MultiPolygon, Point   # Thêm Point

# ------------------------------------------------------------
# 1. Tạo thư mục data nếu chưa có
# ------------------------------------------------------------
data_dir = 'data'
if not os.path.exists(data_dir):
    os.makedirs(data_dir)

# ------------------------------------------------------------
# 2. Lấy polygon của hai quận và mở rộng để đạt ~50k nút
# ------------------------------------------------------------
# Geocode tên quận – dùng "district" để tránh nhầm với phường
gdf_hk = ox.geocode_to_gdf("Hoàn Kiếm District, Hanoi, Vietnam")
gdf_bd = ox.geocode_to_gdf("Ba Đình District, Hanoi, Vietnam")

# Hợp nhất polygon (dùng union_all() nếu có, nếu không dùng unary_union)
try:
    # Shapely >= 2.0
    union_poly = gdf_hk.union_all().union(gdf_bd.union_all())
except AttributeError:
    # Shapely < 2.0
    union_poly = gdf_hk.unary_union.union(gdf_bd.unary_union)

# Đệm mở rộng: bắt đầu với 0.03 độ (~3.3 km) và tăng dần nếu chưa đủ nút
buffer_deg = 0.03
target_nodes = 45000

place_name = "Hà Nội, Việt Nam"
print(f"Đang tải toàn bộ {place_name} ...")
G_hanoi = ox.graph_from_place(place_name, network_type='drive')

# Lặp tăng buffer cho đến khi đủ nút
while True:
    buffered_poly = union_poly.buffer(buffer_deg)
    # Lấy bounding box của polygon đệm
    minx, miny, maxx, maxy = buffered_poly.bounds
    # Lọc nút nằm trong bounding box và sau đó kiểm tra nằm trong polygon
    nodes_to_keep = []
    for node, data in G_hanoi.nodes(data=True):
        p = (data['x'], data['y'])
        if minx <= p[0] <= maxx and miny <= p[1] <= maxy:
            if buffered_poly.contains(Point(p)):   # Point đã được import
                nodes_to_keep.append(node)
    G_sub = G_hanoi.subgraph(nodes_to_keep).copy()
    # Lấy thành phần liên thông mạnh lớn nhất (strongly connected)
    # Vì giữ đồ thị có hướng → cần strongly connected để đảm bảo
    # từ nút bất kỳ đều đi được tới nút bất kỳ khác
    try:
        G_sub = ox.utils_graph.get_largest_component(G_sub, strongly=True)
    except AttributeError:
        try:
            G_sub = ox.utils.get_largest_component(G_sub, strongly=True)
        except AttributeError:
            # fallback thủ công: dùng strongly_connected_components cho đồ thị có hướng
            if G_sub.is_directed():
                largest_cc = max(nx.strongly_connected_components(G_sub), key=len)
            else:
                largest_cc = max(nx.connected_components(G_sub), key=len)
            G_sub = G_sub.subgraph(largest_cc).copy()
    
    n_nodes = G_sub.number_of_nodes()
    print(f"Buffer = {buffer_deg}° -> {n_nodes} nút")
    if n_nodes >= target_nodes:
        break
    else:
        buffer_deg += 0.01   # tăng ~1.1 km

# ------------------------------------------------------------
# 3. Đơn giản hóa topology (nếu có thể)
# ------------------------------------------------------------
try:
    G_sub = ox.simplify_graph(G_sub)
except Exception as e:
    print(f"Simplify warning: {e}")

print(f"Đồ thị cuối cùng: {G_sub.number_of_nodes()} nút, {G_sub.number_of_edges()} cạnh")

# ------------------------------------------------------------
# 4. Lưu đồ thị (dạng MultiDiGraph – hướng, chưa vô hướng)
# ------------------------------------------------------------
output_path = os.path.join(data_dir, 'hanoi_hoankiem_badinh.graphml')
ox.save_graphml(G_sub, filepath=output_path)
print(f"Đã lưu đồ thị vào {output_path}")