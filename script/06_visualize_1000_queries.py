import os
import osmnx as ox
import networkx as nx
import folium
import numpy as np
import webbrowser
import http.server
import socketserver
import threading
import time
import socket
from shapely.geometry import Polygon, MultiPolygon, MultiPoint, Point as ShapelyPoint
import matplotlib.cm as cm
import matplotlib.colors as mcolors

# ------------------------------------------------------------
# Hàm chuyển đồ thị có hướng → vô hướng (giữ MultiGraph)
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
# 1. Đường dẫn dữ liệu
# ------------------------------------------------------------
data_dir = os.path.join(os.path.dirname(__file__), 'data')
graphml_path = os.path.join(data_dir, 'hanoi_hoankiem_badinh.graphml')
queries_osm_file = os.path.join(data_dir, 'queries_1000_osm.txt')   # ưu tiên dùng file OSM
queries_idx_file = os.path.join(data_dir, 'queries_1000.txt')       # fallback

if not os.path.exists(graphml_path):
    print(f"Error: Không tìm thấy file đồ thị {graphml_path}")
    exit(1)

# ------------------------------------------------------------
# 2. Đọc đồ thị & chuyển vô hướng
# ------------------------------------------------------------
print("Đang đọc đồ thị...")
G_directed = ox.load_graphml(graphml_path)
G = get_undirected_safe(G_directed)
nodes_list = list(G.nodes())   # chỉ dùng nếu cần fallback

# ------------------------------------------------------------
# 3. Xây dựng phạm vi khu vực (bao lồi + đệm) – giống 04_visualize_map.py
# ------------------------------------------------------------
print("Đang xây dựng phạm vi khu vực...")
all_points = [ShapelyPoint(data['x'], data['y']) for _, data in G.nodes(data=True)]
graph_boundary = MultiPoint(all_points).convex_hull           # bao lồi chính xác
graph_boundary_buffered = graph_boundary.buffer(0.008)        # nới rộng nhẹ để nhìn rõ

# ------------------------------------------------------------
# 4. Đọc queries (ưu tiên file OSM ID, nếu không có thì dùng file chỉ số)
# ------------------------------------------------------------
query_pairs_osm = []   # lưu (start_osm, goal_osm)
use_osm_file = False

if os.path.exists(queries_osm_file):
    print(f"Đọc queries từ file OSM: {queries_osm_file}...")
    with open(queries_osm_file, 'r') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) >= 2:
                start_osm = int(parts[0])
                goal_osm = int(parts[1])
                query_pairs_osm.append((start_osm, goal_osm))
    use_osm_file = True
else:
    print(f"Không tìm thấy {queries_osm_file}, dùng file chỉ số {queries_idx_file}")
    if not os.path.exists(queries_idx_file):
        print(f"Error: Cả hai file queries_1000_osm.txt và queries_1000.txt đều không tồn tại.")
        exit(1)
    with open(queries_idx_file, 'r') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) >= 2:
                s_idx = int(parts[0])
                g_idx = int(parts[1])
                # Chuyển sang OSM ID bằng nodes_list (thứ tự khớp với CSR)
                start_osm = nodes_list[s_idx]
                goal_osm = nodes_list[g_idx]
                query_pairs_osm.append((start_osm, goal_osm))

total_queries = len(query_pairs_osm)
print(f"Tổng số query: {total_queries}")

# ------------------------------------------------------------
# 5. Tìm đường đi trực tiếp từ OSM ID
# ------------------------------------------------------------
routes = []
print(f"Đang tìm đường đi cho {total_queries} queries...")
for idx, (start_osm, goal_osm) in enumerate(query_pairs_osm):
    try:
        route = nx.shortest_path(G, start_osm, goal_osm, weight='length')
        routes.append(route)
    except nx.NetworkXNoPath:
        routes.append([])
    if (idx+1) % 100 == 0:
        print(f"  Đã xử lý {idx+1}/{total_queries}")

valid = sum(1 for r in routes if r)
print(f"Đã tìm thấy {valid} đường đi.")

# ------------------------------------------------------------
# 6. Tạo 1000 màu HSV
# ------------------------------------------------------------
cmap = cm.get_cmap('hsv', total_queries)
hex_colors = [mcolors.to_hex(cmap(i)) for i in range(total_queries)]

# ------------------------------------------------------------
# 7. Tạo bản đồ Folium
# ------------------------------------------------------------
print("Đang tạo bản đồ HTML...")
centroid = graph_boundary_buffered.centroid
center_lat, center_lon = centroid.y, centroid.x

m = folium.Map(location=[center_lat, center_lon], zoom_start=14, tiles='cartodbpositron')

# Hàm vẽ polygon (dùng lại từ 04_visualize_map.py)
def add_polygon(polygon, map_obj, color, name, fill_opacity=0.1, dash_array=None, weight=2):
    style = {
        'fillColor': color,
        'color': color,
        'weight': weight,
        'fillOpacity': fill_opacity
    }
    if dash_array:
        style['dashArray'] = dash_array

    if isinstance(polygon, Polygon):
        folium.GeoJson(
            polygon.__geo_interface__,
            style_function=lambda x, s=style: s,
            tooltip=name
        ).add_to(map_obj)
    elif isinstance(polygon, MultiPolygon):
        for geom in polygon.geoms:
            add_polygon(geom, map_obj, color, name, fill_opacity, dash_array, weight)

# Vẽ vùng đệm (tô xanh nhạt)
add_polygon(graph_boundary_buffered, m, '#1f77b4', 'Khu vực đồ thị đã tải (bao lồi + đệm)', fill_opacity=0.1, weight=3)
# Vẽ đường bao lồi chính xác (viền xanh đậm)
add_polygon(graph_boundary, m, 'darkblue', 'Bao lồi chính xác', fill_opacity=0.0, weight=3)

# Vẽ 1000 tuyến đường với màu HSV
print("Đang vẽ các tuyến đường lên bản đồ...")
for i, route in enumerate(routes):
    if not route:
        continue
    color = hex_colors[i]
    coords = [(G.nodes[n]['y'], G.nodes[n]['x']) for n in route]
    folium.PolyLine(
        coords,
        color=color,
        weight=1.5,
        opacity=0.5,
        tooltip=f"Query {i+1}"
    ).add_to(m)

# Lưu HTML
output_html = os.path.join(data_dir, 'map_visualization_1000_queries.html')
m.save(output_html)
print(f"Đã lưu bản đồ tại {output_html} (file có thể khá lớn)")

# ------------------------------------------------------------
# 8. Tự động mở trình duyệt
# ------------------------------------------------------------
def get_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        return s.getsockname()[1]

PORT = get_free_port()

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

os.chdir(data_dir)
server = socketserver.TCPServer(("", PORT), QuietHandler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
time.sleep(0.5)

url = f'http://localhost:{PORT}/map_visualization_1000_queries.html'
print(f"\n=========================================")
print(f"  Mở bản đồ bằng link: {url}")
print(f"=========================================\n")

try:
    webbrowser.open(url)
except:
    print("Không thể tự động mở, hãy copy link trên vào trình duyệt.")

print("Nhấn Ctrl+C để dừng server và thoát.")
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    server.shutdown()
    print("Đã dừng server.")