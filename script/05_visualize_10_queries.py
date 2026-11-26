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
from shapely.geometry import Polygon, MultiPolygon

# ------------------------------------------------------------
# Hàm tương thích chuyển đồ thị có hướng → vô hướng (giữ MultiGraph)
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
# 1. Đường dẫn
# ------------------------------------------------------------
data_dir = os.path.join(os.path.dirname(__file__), 'data')
graphml_path = os.path.join(data_dir, 'hanoi_hoankiem_badinh.graphml')
queries_path = os.path.join(data_dir, 'queries_10.txt')

if not os.path.exists(graphml_path):
    exit(f"Error: Không tìm thấy {graphml_path}")
if not os.path.exists(queries_path):
    exit(f"Error: Không tìm thấy {queries_path}")

# ------------------------------------------------------------
# 2. Đọc đồ thị VÔ HƯỚNG (khớp CSR)
# ------------------------------------------------------------
print("Đang đọc đồ thị...")
G_directed = ox.load_graphml(graphml_path)
G = get_undirected_safe(G_directed)
nodes_list = list(G.nodes())

# ------------------------------------------------------------
# 3. Đọc 10 queries
# ------------------------------------------------------------
query_pairs = []
with open(queries_path, 'r') as f:
    for line in f:
        s, g = map(int, line.split())
        query_pairs.append((s, g))

# ------------------------------------------------------------
# 4. Tìm đường đi + màu sắc
# ------------------------------------------------------------
routes = []
# Các màu Folium Icon hỗ trợ (10 màu phân biệt)
icon_colors = ['red', 'blue', 'green', 'orange', 'purple',
               'darkred', 'darkblue', 'darkgreen', 'cadetblue', 'pink']

query_names = [
    "Hồ Hoàn Kiếm → Lăng Chủ tịch",
    "Nhà hát Lớn → Chùa Một Cột",
    "Đền Ngọc Sơn → Hoàng thành",
    "Ô Quan Chưởng → Quảng trường Ba Đình",
    "Chợ Đồng Xuân → Phủ Chủ tịch",
    "Nhà thờ Lớn → Bắc Môn",
    "Múa rối Thăng Long → Bảo tàng HCM",
    "Tràng Tiền Plaza → Cột cờ HN",
    "Hồ Hoàn Kiếm → Bảo tàng LSQS",
    "Phố Hàng Mã → Văn Miếu"
]

print("Đang tìm đường đi...")
for i, (s_idx, g_idx) in enumerate(query_pairs):
    start_node = nodes_list[s_idx]
    goal_node  = nodes_list[g_idx]
    try:
        route = nx.shortest_path(G, start_node, goal_node, weight='length')
        routes.append((i+1, route, icon_colors[i % len(icon_colors)]))
        print(f"Query {i+1}: {len(route)} nút")
    except Exception as e:
        print(f"Query {i+1}: không tìm thấy đường - {e}")

# ------------------------------------------------------------
# 5. Lấy ranh giới quận & vùng đệm
# ------------------------------------------------------------
print("Đang lấy polygon phạm vi...")
try:
    gdf_hk = ox.geocode_to_gdf("Hoàn Kiếm District, Hanoi, Vietnam")
    gdf_bd = ox.geocode_to_gdf("Ba Đình District, Hanoi, Vietnam")
    try:
        union_poly = gdf_hk.union_all().union(gdf_bd.union_all())
    except AttributeError:
        union_poly = gdf_hk.unary_union.union(gdf_bd.unary_union)
    buffered_poly = union_poly.buffer(0.03)
except Exception as e:
    print(f"Không lấy được polygon quận ({e}). Dùng bao lồi.")
    from shapely.geometry import MultiPoint, Point as ShapelyPoint
    pts = [ShapelyPoint(data['x'], data['y']) for _, data in G.nodes(data=True)]
    buffered_poly = MultiPoint(pts).convex_hull
    union_poly = None

# ------------------------------------------------------------
# 6. Tạo bản đồ Folium
# ------------------------------------------------------------
print("Đang tạo bản đồ HTML...")
if buffered_poly:
    centroid = buffered_poly.centroid
    center_lat, center_lon = centroid.y, centroid.x
else:
    center_lat, center_lon = 21.03, 105.83

m = folium.Map(location=[center_lat, center_lon], zoom_start=13, tiles='cartodbpositron')

# Hàm thêm polygon
def add_polygon(poly, map_obj, color, name, fill_opacity=0.1):
    style = {'fillColor': color, 'color': color, 'weight': 2, 'fillOpacity': fill_opacity}
    if isinstance(poly, Polygon):
        folium.GeoJson(poly.__geo_interface__, style_function=lambda x, s=style: s,
                       tooltip=name).add_to(map_obj)
    elif isinstance(poly, MultiPolygon):
        for geom in poly.geoms:
            add_polygon(geom, map_obj, color, name, fill_opacity)

if buffered_poly:
    add_polygon(buffered_poly, m, 'blue', 'Phạm vi đệm (Buffer)')
if union_poly:
    add_polygon(union_poly, m, 'green', 'Ranh giới gốc (Hoàn Kiếm & Ba Đình)')

# Vẽ 10 tuyến đường + marker
for qid, route, color in routes:
    coords = [(G.nodes[n]['y'], G.nodes[n]['x']) for n in route]
    folium.PolyLine(coords, color=color, weight=5, opacity=0.9,
                    tooltip=f"Query {qid}").add_to(m)
    # Marker start
    folium.Marker(
        location=coords[0],
        popup=f"Q{qid} Start<br>{query_names[qid-1]}",
        icon=folium.Icon(color=color, icon='play')
    ).add_to(m)
    # Marker goal
    folium.Marker(
        location=coords[-1],
        popup=f"Q{qid} Goal<br>{query_names[qid-1]}",
        icon=folium.Icon(color=color, icon='flag')
    ).add_to(m)

# Vẽ một phần đồ thị nền (5000 cạnh ngẫu nhiên)
print("Vẽ nền đồ thị...")
edges = list(G.edges())
sample_size = min(5000, len(edges))
rng = np.random.default_rng(42)
sample_edges = rng.choice(len(edges), size=sample_size, replace=False)
for idx in sample_edges:
    u, v = edges[idx]
    u_lat, u_lon = G.nodes[u]['y'], G.nodes[u]['x']
    v_lat, v_lon = G.nodes[v]['y'], G.nodes[v]['x']
    folium.PolyLine([(u_lat, u_lon), (v_lat, v_lon)],
                    color='#999999', weight=0.5, opacity=0.3).add_to(m)

# Lưu HTML
output_html = os.path.join(data_dir, 'map_visualization_10_queries.html')
m.save(output_html)
print(f"Đã lưu bản đồ tại {output_html}")

# ------------------------------------------------------------
# 7. Tự động mở trình duyệt (tìm cổng trống, in link rõ ràng)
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

url = f'http://localhost:{PORT}/map_visualization_10_queries.html'
print(f"\n=========================================")
print(f"  Mở bản đồ bằng link: {url}")
print(f"=========================================\n")

try:
    webbrowser.open(url)
    print("Đã tự động mở trình duyệt (nếu không được, hãy copy link trên).")
except:
    print("Không thể tự động mở, hãy copy link trên vào trình duyệt.")

print("Nhấn Ctrl+C để dừng server và thoát.")
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    server.shutdown()
    print("Đã dừng server.")