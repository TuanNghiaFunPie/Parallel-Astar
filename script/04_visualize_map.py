import os
import osmnx as ox
import folium
import numpy as np
import webbrowser
import http.server
import socketserver
import threading
import time
import socket
from shapely.geometry import Polygon, MultiPolygon, MultiPoint, Point as ShapelyPoint

# ------------------------------------------------------------
# 1. Đường dẫn dữ liệu
# ------------------------------------------------------------
data_dir = os.path.join(os.path.dirname(__file__), 'data')
graphml_path = os.path.join(data_dir, 'hanoi_hoankiem_badinh.graphml')

if not os.path.exists(graphml_path):
    print(f"Error: Không tìm thấy file đồ thị {graphml_path}")
    print("Vui lòng chạy 01_download_osm.py trước.")
    exit(1)

# ------------------------------------------------------------
# 2. Đọc đồ thị
# ------------------------------------------------------------
print("Đang đọc đồ thị...")
G = ox.load_graphml(graphml_path)

# ------------------------------------------------------------
# 3. Xây dựng phạm vi khu vực đã tải (bao lồi + vùng đệm)
# ------------------------------------------------------------
print("Đang xây dựng phạm vi khu vực đã tải...")
all_points = [ShapelyPoint(data['x'], data['y']) for _, data in G.nodes(data=True)]
graph_boundary = MultiPoint(all_points).convex_hull       # bao lồi chính xác
graph_boundary_buffered = graph_boundary.buffer(0.008)    # nới rộng nhẹ để nhìn rõ

# Lấy ranh giới 2 quận gốc (nếu có)
union_poly = None
try:
    gdf_hk = ox.geocode_to_gdf("Hoàn Kiếm District, Hanoi, Vietnam")
    gdf_bd = ox.geocode_to_gdf("Ba Đình District, Hanoi, Vietnam")
    try:
        union_poly = gdf_hk.union_all().union(gdf_bd.union_all())
    except AttributeError:
        union_poly = gdf_hk.unary_union.union(gdf_bd.unary_union)
except Exception as e:
    print(f"Không lấy được polygon quận ({e}). Chỉ hiển thị bao lồi đồ thị.")

# ------------------------------------------------------------
# 4. Tạo bản đồ tương tác với Folium
# ------------------------------------------------------------
print("Đang tạo bản đồ HTML...")

centroid = graph_boundary_buffered.centroid
center_lat, center_lon = centroid.y, centroid.x

# Zoom 14 để thấy chi tiết
m = folium.Map(location=[center_lat, center_lon], zoom_start=14, tiles='cartodbpositron')

# Hàm thêm polygon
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

# 1) Vùng đệm quanh bao lồi (tô xanh nhạt, viền đậm)
add_polygon(graph_boundary_buffered, m, '#1f77b4', 'Khu vực đồ thị đã tải (bao lồi + đệm)', fill_opacity=0.1, weight=3)

# 2) Đường bao lồi chính xác (viền xanh đậm)
add_polygon(graph_boundary, m, 'darkblue', 'Bao lồi chính xác', fill_opacity=0.0, weight=3)

# 3) Ranh giới hai quận gốc (nếu có)
if union_poly:
    add_polygon(union_poly, m, 'green', 'Ranh giới Hoàn Kiếm & Ba Đình', fill_opacity=0.15, dash_array='5,5', weight=2)


# Lưu file HTML
output_html = os.path.join(data_dir, 'area_map.html')
m.save(output_html)
print(f"Đã lưu bản đồ khu vực vào {output_html}")

# ------------------------------------------------------------
# 6. Tự động mở bản đồ bằng HTTP server (dùng cổng trống)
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

url = f'http://localhost:{PORT}/area_map.html'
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