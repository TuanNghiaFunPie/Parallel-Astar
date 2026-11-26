# Parallel A* Pathfinding on GPU using CUDA

A high-performance implementation of the A* pathfinding algorithm optimized for GPU execution using CUDA, compared against sequential CPU implementations. This project demonstrates parallel computing techniques applied to real-world routing problems on the Hanoi street network.

## ðŸ“‹ Project Overview

This project implements and benchmarks:
- **CPU Sequential A***: Single-threaded baseline in Python
- **GPU Parallel A***: Task-level parallelism with multiple threads per block

**Dataset**: OpenStreetMap road network of Hanoi (~45,000 nodes, ~120,000 edges)
- Coverage: HoÃ n Kiáº¿m and Ba ÄÃ¬nh districts
- Graph type: Directed network (preserves one-way streets)
- Graph Format: Compressed Sparse Row (CSR) - optimized for sparse graph storage and GPU memory efficiency

---

## ðŸŽ¯ Key Features

âœ… **GPU Acceleration**: CUDA implementation for massive parallelism  
âœ… **Real-world Data**: OSM street network with realistic pathfinding queries  
âœ… **Benchmark Suite**: Scalability analysis with 10 and 1,000 query batches  
âœ… **Visualization**: Interactive maps showing query locations and optimal paths  
âœ… **Cross-Platform**: Works on Windows, Linux, macOS with relative paths

---

## ðŸ”§ Prerequisites & Installation

### System Requirements

**Windows:**
- Windows 10/11
- 8GB RAM (16GB recommended)
- NVIDIA GPU (GTX 1050 or better)

**Linux/macOS:**
- Ubuntu 18.04+, CentOS 7+, or macOS 10.14+
- 8GB RAM (16GB recommended)
- NVIDIA GPU with CUDA support

### Required Software

1. **Python 3.8+**
   ```bash
   python --version  # Check version
   ```
   Download: https://www.python.org/downloads/

2. **CUDA Toolkit 11.0+** (for GPU support)
   ```bash
   nvcc --version  # Check CUDA version
   ```
   Download: https://developer.nvidia.com/cuda-downloads

3. **C++ Compiler**
   - Windows: Visual Studio Build Tools (included with CUDA)
   - Linux: GCC (`sudo apt-get install build-essential`)
   - macOS: Xcode Command Line Tools (`xcode-select --install`)

### Installation Steps

**1. Clone or download the project:**
```bash
git clone https://github.com/TuanNghiaFunPie/Parallel-Astar.git
cd Parallel-Astar
```

**2. Create Python virtual environment:**
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```
You should see `(venv)` prefix in your terminal.

**3. Install Python dependencies:**
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**4. Prepare data (one-time setup):**
```bash
python script/01_download_osm.py        # Download Hanoi street network
python script/02_build_csr.py           # Convert to CSR format
python script/03_generate_queries.py    # Generate pathfinding queries
```

**5. Verify setup:**
```bash
python -c "import numpy, osmnx, folium; print('All imports OK!')"
nvcc --version  # Verify CUDA Toolkit
```

---

## ðŸš€ Quick Start - Running Benchmarks

### Method 1: Using Build Scripts (Recommended)

```bash
# Linux/macOS
./compile_and_run.sh cpu_10      # CPU benchmark (10 queries)
./compile_and_run.sh gpu_10      # GPU benchmark (10 queries)
./compile_and_run.sh gpu_1000    # GPU benchmark (1000 queries)
./compile_and_run.sh all         # Run all benchmarks

# Windows
compile_and_run.bat cpu_10       # CPU benchmark
compile_and_run.bat gpu_10       # GPU benchmark
compile_and_run.bat gpu_1000     # GPU benchmark (1000 queries)
compile_and_run.bat all          # Run all benchmarks
```

### Method 2: Direct Execution

**CPU Sequential (10 queries):**
```bash
python script/cpu_seq_10.py
```

**CPU Sequential (1,000 queries):**
```bash
python script/cpu_seq_1000.py
```

**GPU Parallel (10 queries):**
```bash
cd script
nvcc -O2 gpu_par_block_threads_10.cu -o gpu_par_block_threads_10
./gpu_par_block_threads_10
```

**GPU Parallel (1,000 queries):**
```bash
nvcc -O2 gpu_par_block_threads_1000.cu -o gpu_par_block_threads_1000
./gpu_par_block_threads_1000
```

### Visualization

Generate interactive maps showing query routes:
```bash
python script/04_visualize_map.py           # Full map + all routes
python script/05_visualize_10_queries.py    # Map with 10 queries
python script/06_visualize_1000_queries.py  # Map with 1000 queries
```

---

## ðŸ“ Project Structure

```
parallel-astar/
â”œâ”€â”€ script/                    # Main source code
â”‚   â”œâ”€â”€ 01_download_osm.py    # Download Hanoi street network from OSM
â”‚   â”œâ”€â”€ 02_build_csr.py       # Convert graph to CSR format
â”‚   â”œâ”€â”€ 03_generate_queries.py # Generate pathfinding queries
â”‚   â”œâ”€â”€ 04-06_visualize*.py   # Visualization scripts
â”‚   â”œâ”€â”€ cpu_seq_10.py         # CPU baseline (10 queries)
â”‚   â”œâ”€â”€ cpu_seq_1000.py       # CPU baseline (1000 queries)
â”‚   â”œâ”€â”€ gpu_par_block_threads_10.cu    # GPU implementation (10 queries)
â”‚   â”œâ”€â”€ gpu_par_block_threads_1000.cu  # GPU implementation (1000 queries)
â”‚   â”œâ”€â”€ compile_and_run.sh    # Build script (Linux/macOS)
â”‚   â””â”€â”€ compile_and_run.bat   # Build script (Windows)
â”œâ”€â”€ data/                     # OSM graph & query data
â”‚   â”œâ”€â”€ hanoi_hoankiem_badinh.graphml  # Original OSM graph
â”‚   â”œâ”€â”€ graph_csr.npz         # CSR format (row_ptr, col_index, data)
â”‚   â”œâ”€â”€ queries_10.txt        # 10 landmark queries
â”‚   â”œâ”€â”€ queries_1000.txt      # 1000 random queries
â”‚   â””â”€â”€ *.html                # Interactive map visualizations
â”œâ”€â”€ cache/                    # Internal cache (query results)
â”œâ”€â”€ requirements.txt          # Python dependencies
â”œâ”€â”€ README.md                 # This file
â”œâ”€â”€ SETUP.md                  # Detailed setup (for reference)
â”œâ”€â”€ IMPLEMENTATION_NOTES.md   # Technical deep dive
â”œâ”€â”€ CONTRIBUTING.md           # Contribution guidelines
â”œâ”€â”€ LICENSE                   # MIT License
â””â”€â”€ .gitignore               # Git ignore patterns
```

**Separation of Concerns:**
- `script/` - All execution logic (data processing, algorithms, visualization)
- `data/` - Input datasets and generated results
- `cache/` - Intermediate computation results
- Root directory - Configuration, documentation, metadata

---

## ðŸ“š Documentation

- **[IMPLEMENTATION_NOTES.md](IMPLEMENTATION_NOTES.md)** - Technical architecture, algorithm details, GPU optimization strategies
- **[CONTRIBUTING.md](CONTRIBUTING.md)** - How to contribute, code style, PR guidelines

---

## âš™ï¸ Troubleshooting

### Python Import Errors
```bash
# Ensure virtual environment is activated
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install --upgrade -r requirements.txt
```

### CUDA Not Found
```bash
# Check CUDA installation
nvcc --version

# If not found, install CUDA Toolkit from:
# https://developer.nvidia.com/cuda-downloads
```

### Build Errors on Windows
- Ensure Visual Studio Build Tools are installed
- Check that CUDA Toolkit matches your Visual Studio version
- Run in **Developer Command Prompt**

### Permission Denied (Linux/macOS)
```bash
chmod +x compile_and_run.sh
./compile_and_run.sh all
```

---

## ðŸ“Š Benchmark Results

Expected performance (on NVIDIA GTX 1080):
- **CPU (10 queries)**: ~150-200 ms
- **GPU (10 queries)**: ~50-80 ms
- **GPU (1000 queries)**: ~400-600 ms (batched)

See output files in `data/` after running benchmarks.

---

## ðŸ“– FAQ

**Q: Why CSR format?**  
A: Road networks are sparse. CSR saves ~98% memory vs dense matrix (0.66 MB vs 8 GB).

**Q: Can I run without GPU?**  
A: Yes, CPU scripts run on any Python environment. GPU scripts require NVIDIA GPU + CUDA.

**Q: How do I add new queries?**  
A: Edit `script/03_generate_queries.py` to change query generation logic, then rerun.

**Q: Why are results different each run?**  
A: GPU floating-point operations have minor precision variations; CPU is deterministic.

---

## ðŸ“„ License

MIT License - see [LICENSE](LICENSE) for details.

---

## ðŸ¤ Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

**Questions?** Open an issue or check [IMPLEMENTATION_NOTES.md](IMPLEMENTATION_NOTES.md) for technical details.
---

## ðŸ”§ Chi tiáº¿t Thuáº­t toÃ¡n

### Thuáº­t toÃ¡n A* (A* Pathfinding)

**CÃ´ng thá»©c:** $f(n) = g(n) + h(n)$

- $g(n)$: Chi phÃ­ thá»±c táº¿ tá»« Ä‘iá»ƒm báº¯t Ä‘áº§u Ä‘áº¿n nÃºt $n$
- $h(n)$: Æ¯á»›c lÆ°á»£ng heuristic tá»« $n$ Ä‘áº¿n Ä‘Ã­ch (khoáº£ng cÃ¡ch Euclidean trÃªn tá»a Ä‘á»™ UTM)
- $f(n)$: Tá»•ng chi phÃ­ Æ°á»›c tÃ­nh

**CÆ¡ cháº¿ hoáº¡t Ä‘á»™ng:**
- Duy trÃ¬ **Open Set**: HÃ ng Ä‘á»£i Æ°u tiÃªn (min-heap) sáº¯p xáº¿p theo f-score
- Duy trÃ¬ **Closed Set**: Táº­p há»£p cÃ¡c nÃºt Ä‘Ã£ Ä‘Ã¡nh giÃ¡
- LuÃ´n má»Ÿ rá»™ng nÃºt cÃ³ f-score nhá» nháº¥t
- Dá»«ng khi Ä‘áº¡t Ä‘áº¿n Ä‘Ã­ch

**TÃ­nh cháº¥t Admissible:**
VÃ¬ $h(n)$ lÃ  khoáº£ng cÃ¡ch Euclidean (khÃ´ng bao giá» Ä‘Ã¡nh giÃ¡ quÃ¡ cao chi phÃ­ thá»±c táº¿), nÃªn A* luÃ´n tÃ¬m ra Ä‘Æ°á»ng Ä‘i tá»‘i Æ°u.

### Biá»ƒu diá»…n Äá»“ thá»‹: Compressed Sparse Row (CSR)

**Táº¡i sao CSR?**
- **Tiáº¿t kiá»‡m bá»™ nhá»›:** $O(N + E)$ so vá»›i $O(N^2)$ cá»§a ma tráº­n ká»
  - DÃ y Ä‘áº·c: 45K Ã— 45K = **2.025 tá»· Ã´** â‰ˆ **8GB** (khÃ´ng kháº£ thi)
  - CSR: ~45K + 120K = **165K Ã´** â‰ˆ **0.66MB** (kháº£ thi)
- **Truy cáº­p bá»™ nhá»› GPU tá»‘i Æ°u (Coalescing):** Dá»¯ liá»‡u liÃªn tá»¥c â†’ cache tá»‘t
- **TÃ¬m kiáº¿m lÃ¢n cáº­n nhanh:** `neighbors(u) = col_index[row_ptr[u]:row_ptr[u+1]]`

**Cáº¥u trÃºc CSR:**
```
row_ptr[i]     = chá»‰ sá»‘ báº¯t Ä‘áº§u trong col_index cho cÃ¡c lÃ¢n cáº­n cá»§a nÃºt i
col_index[]    = ID nÃºt Ä‘Ã­ch (kÃ­ch thÆ°á»›c = sá»‘ cáº¡nh)
edge_weight[]  = trá»ng sá»‘ cáº¡nh/chiá»u dÃ i (kÃ­ch thÆ°á»›c = sá»‘ cáº¡nh)
```

**VÃ­ dá»¥:**
```
Äá»“ thá»‹: 0â†’1(w=5), 0â†’2(w=3), 2â†’1(w=2)

CSR:
  row_ptr   = [0, 2, 2, 3]
  col_index = [1, 2, 1]
  weights   = [5, 3, 2]

LÃ¢n cáº­n(0) = col_index[0:2] = {1, 2}, trá»ng sá»‘ = {5, 3}
```

### Chiáº¿n lÆ°á»£c Song song hÃ³a trÃªn GPU

**Task-level Parallelism:** Má»™t block xá»­ lÃ½ má»™t truy váº¥n
- **Cáº¥p Ä‘á»™ song song:** Táº¥t cáº£ cÃ¡c truy váº¥n (1000 blocks cháº¡y song song cho 1000 queries)
- **Trong má»—i block:** Nhiá»u threads ($T = 128$ hoáº·c 256 threads) há»£p tÃ¡c xá»­ lÃ½ cÃ¹ng má»™t truy váº¥n A*

**Chi tiáº¿t implement:**

```cuda
// Má»™t block = má»™t query
__global__ void astarKernel(...) {
    int qid = blockIdx.x;  // Query ID tá»« block
    
    // Threads trong block há»£p tÃ¡c:
    // - Thread 0: Quáº£n lÃ½ open_set (min-heap)
    // - Threads 0..T-1: Khá»Ÿi táº¡o song song, cáº­p nháº­t g_score
    // - __syncthreads(): Äá»“ng bá»™ hÃ³a
}
```

**Shared Memory Usage:**
```
- s_heapSize: KÃ­ch thÆ°á»›c open_set (heap)
- s_expanded: Sá»‘ lÆ°á»£ng nÃºt Ä‘Ã£ má»Ÿ rá»™ng
- s_maxQ: KÃ­ch thÆ°á»›c tá»‘i Ä‘a cá»§a queue
- s_to_push[64]: NÃºt cáº§n thÃªm vÃ o heap
```

**Æ¯u Ä‘iá»ƒm:**
- âœ“ Nhiá»u queries cháº¡y song song (throughput cao)
- âœ“ Threads trong block há»£p tÃ¡c â†’ khá»Ÿi táº¡o nhanh
- âœ“ Shared memory chia sáº» dá»¯ liá»‡u hiá»‡u quáº£

**Tradeoff:**
- Má»™t block chá»‰ xá»­ lÃ½ Ä‘Æ°á»£c 1 query (khÃ´ng song song hÃ³a trong query)
- Náº¿u query nhá», má»™t sá»‘ threads sáº½ khÃ´ng lÃ m viá»‡c

---

## ðŸ“Š Káº¿t quáº£ Benchmark

### CÃ¡c chá»‰ sá»‘ Äo lÆ°á»ng

Má»—i benchmark thu tháº­p:
1. **Thá»i gian thá»±c hiá»‡n (ms)**: Tá»•ng thá»i gian cho táº¥t cáº£ queries
2. **Sá»‘ nÃºt má»Ÿ rá»™ng**: Sá»‘ nÃºt Ä‘Æ°á»£c A* Ä‘Ã¡nh giÃ¡ (chá»‰ sá»‘ hiá»‡u quáº£ thuáº­t toÃ¡n)
3. **Speedup**: Thá»i gian CPU / Thá»i gian GPU
4. **Throughput**: Queries per second

### Ká»³ vá»ng Hiá»‡u nÄƒng

| Triá»ƒn khai | Batch | Thá»i gian (ms) | NÃºt má»Ÿ rá»™ng | Speedup |
|---|---|---|---|---|
| CPU tuáº§n tá»± | 10 | ~100-300 | ~500-1000/query | 1.0Ã— |
| GPU parallel | 10 | ~30-100 | ~500-1000/query | 2-5Ã— |
| CPU tuáº§n tá»± | 1000 | ~10,000-30,000 | ~500-1000/query | 1.0Ã— |
| GPU parallel | 1000 | ~1,000-5,000 | ~500-1000/query | 5-15Ã— |

**LÆ°u Ã½:** Thá»i gian thá»±c táº¿ phá»¥ thuá»™c vÃ o GPU, CPU, Ä‘á»™ phá»©c táº¡p query, vÃ  sá»‘ threads/block.

**CÃ¡ch cháº¡y benchmark:**
```bash
# 10 queries
python script/cpu_seq_10.py
cd script && ./gpu_par_block_threads_10

# 1000 queries
python script/cpu_seq_1000.py
cd script && ./gpu_par_block_threads_1000
```

---

## ðŸ’¡ Chi tiáº¿t Triá»ƒn khai

### Tá»‘i Æ°u hÃ³a Bá»™ nhá»› trÃªn GPU

**Shared Memory (má»—i block):**
```cuda
__shared__ int s_heapSize;     // KÃ­ch thÆ°á»›c open_set
__shared__ int s_expanded;     // NÃºt Ä‘Ã£ má»Ÿ rá»™ng
__shared__ Node s_to_push[64]; // Buffer thÃªm nÃºt vÃ o heap
```

**Global Memory:**
```cuda
float* g         // g_score array (V pháº§n tá»­)
int* p           // parent array (V pháº§n tá»­)
Node* heap       // open_set heap (V pháº§n tá»­)
bool* closed     // closed set (V pháº§n tá»­)
```

**Registers:** Loop counters, temporary values

### Chiáº¿n lÆ°á»£c Äá»“ng bá»™ hÃ³a

- **Block-level:** `__syncthreads()` Ä‘á»ƒ threads há»£p tÃ¡c
- **Query-level:** KhÃ´ng cáº§n Ä‘á»“ng bá»™ giá»¯a blocks (query Ä‘á»™c láº­p)

### Khá»Ÿi táº¡o Hiá»‡u quáº£

```cuda
// Threads chia sáº» khá»Ÿi táº¡o arrays
for(int i=threadIdx.x; i<V; i+=blockDim.x){
    g[i] = INFINITY;
    p[i] = -1;
    closed[i] = false;
}
__syncthreads();  // Äá»£i táº¥t cáº£ threads
```

### Quáº£n lÃ½ Open Set (Min-Heap)

Thread 0 chÃ­nh quáº£n lÃ½ heap:
- **Push:** ThÃªm nÃºt má»›i vÃ o heap (bubble-up)
- **Pop:** Láº¥y nÃºt cÃ³ f-score nhá» nháº¥t (heapify-down)
- **Thread khÃ¡c:** Chá»‰ Ä‘á»c káº¿t quáº£ thÃ´ng qua shared memory

### HÃ m Heuristic

- **Khoáº£ng cÃ¡ch Euclidean:** TÃ­nh trÃªn tá»a Ä‘á»™ UTM (mÃ©t)
- **Admissible:** KhÃ´ng bao giá» Ä‘Ã¡nh giÃ¡ quÃ¡ cao chi phÃ­ thá»±c táº¿
- **Consistent:** $h(n) \leq \text{cost}(n \to m) + h(m)$ cho má»i cáº¡nh

**CÃ´ng thá»©c:**
$$h(n) = \sqrt{(x_n - x_{\text{goal}})^2 + (y_n - y_{\text{goal}})^2}$$

CÃ¡ch tÃ­nh trÃªn GPU (CUDA):
```cuda
float heuristic(int u, int goal, const float* coords) {
    float dx = coords[2*u] - coords[2*goal];
    float dy = coords[2*u+1] - coords[2*goal+1];
    return sqrt(dx*dx + dy*dy);
}
```

---

## ðŸ“ˆ PhÃ¢n tÃ­ch Scaling

**10 queries:**
- Kiá»ƒm tra tÃ­nh Ä‘Ãºng cá»§a thuáº­t toÃ¡n
- Overhead kernel launch cÃ³ áº£nh hÆ°á»Ÿng

**1000 queries:**
- Cho tháº¥y lá»£i Ã­ch song song hÃ³a
- GPU hoÃ n toÃ n chiáº¿m Æ°u tháº¿
- Amortized kernel overhead

**Xu hÆ°á»›ng:** GPU tá»‘t hÆ¡n CPU khi sá»‘ lÆ°á»£ng queries tÄƒng.

---

## ðŸ› ï¸ BiÃªn dá»‹ch tá»« Source

### Windows
```bash
cd script
nvcc -O2 gpu_par_block_threads_10.cu -o gpu_par_block_threads_10.exe
gpu_par_block_threads_10.exe
```

### Linux
```bash
cd script
nvcc -O2 gpu_par_block_threads_10.cu -o gpu_par_block_threads_10
./gpu_par_block_threads_10
```

---

## ðŸ“š CÃ´ng nghá»‡ Sá»­ dá»¥ng

- **CUDA C++**: GPU programming, parallel algorithms
- **Python**: Data preprocessing, CPU baseline
- **OSMnx**: OpenStreetMap data integration
- **NetworkX**: Graph data structures
- **NumPy**: Array processing
- **Folium**: Interactive mapping
- **Pyproj**: Coordinate transformation (lat/lon â†” UTM)

---

## ðŸ“„ Nguá»“n Dá»¯ liá»‡u

- **Máº¡ng Ä‘Æ°á»ng HÃ  Ná»™i:** OpenStreetMap (qua thÆ° viá»‡n OSMnx)
- **Pháº¡m vi:** Quáº­n HoÃ n Kiáº¿m vÃ  Ba ÄÃ¬nh
- **Loáº¡i máº¡ng:** CÃ¡c Ä‘Æ°á»ng xe Ã´ tÃ´ (drive)
- **Sá»‘ nÃºt:** ~45,000 | **Sá»‘ cáº¡nh:** ~120,000

---

## ðŸ“ Giáº¥y phÃ©p

MIT License - Xem file LICENSE Ä‘á»ƒ chi tiáº¿t

---

## ðŸ”— TÃ i liá»‡u Tham kháº£o

- [A* Search Algorithm - Wikipedia](https://en.wikipedia.org/wiki/A*_search_algorithm)
- [CUDA C++ Programming Guide](https://docs.nvidia.com/cuda/cuda-c-programming-guide/)
- [CSR Format - Wikipedia](https://en.wikipedia.org/wiki/Sparse_matrix#Compressed_sparse_row_(CSR,_CRS_or_Yale_format))
- [OSMnx Documentation](https://osmnx.readthedocs.io/)
- [UTM Coordinate System](https://en.wikipedia.org/wiki/Universal_Transverse_Mercator_coordinate_system)

---

## â“ CÃ¢u há»i ThÆ°á»ng gáº·p

**Q: Táº¡i sao GPU cháº­m hÆ¡n CPU vá»›i 10 queries?**  
A: Overhead khá»Ÿi táº¡o kernel. GPU tá»a sÃ¡ng khi queries > 100+ khi amortized overhead.

**Q: TÃ´i cÃ³ thá»ƒ dÃ¹ng thÃ nh phá»‘ khÃ¡c khÃ´ng?**  
A: CÃ³! Sá»­a `script/01_download_osm.py` Ä‘á»ƒ chá»‰ Ä‘á»‹nh khu vá»±c khÃ¡c via `ox.geocode_to_gdf()`.

**Q: Táº¡i sao CSR thay vÃ¬ ma tráº­n ká»?**  
A: CSR tiáº¿t kiá»‡m 99.9% bá»™ nhá»› cho Ä‘á»“ thá»‹ thÆ°a + GPU coalesced access nhanh hÆ¡n.

**Q: Sá»‘ threads per block tá»‘i Æ°u lÃ  bao nhiÃªu?**  
A: ThÆ°á»ng 128 hoáº·c 256 threads. Phá»¥ thuá»™c GPU, register pressure, shared memory.

**Q: LÃ m sao Ä‘á»ƒ profile GPU code?**  
A: DÃ¹ng NVIDIA Nsight Systems:
```bash
nsys profile ./script/gpu_par_block_threads_10
```

**Q: Káº¿t quáº£ Ä‘Æ°á»ng Ä‘i cÃ³ khÃ¡c nhau giá»¯a CPU vÃ  GPU khÃ´ng?**  
A: KhÃ´ng - cáº£ hai cÃ¹ng implement A*, chá»‰ khÃ¡c pháº§n cá»©ng thá»±c thi.

---

**Cáº­p nháº­t cuá»‘i:** ThÃ¡ng 6, 2026  

