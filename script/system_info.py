import platform
import subprocess
import psutil
import re

def run_cmd(cmd):
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        return result.stdout.strip()
    except:
        return "Không lấy được thông tin"

print("=" * 60)
print("CẤU HÌNH MÁY THỰC NGHIỆM (CHI TIẾT)")
print("=" * 60)

# --- Hệ điều hành ---
print("\n--- Hệ điều hành ---")
print(platform.platform())

# --- CPU ---
print("\n--- CPU ---")
# Lấy tên CPU từ /proc/cpuinfo (WSL2 thường có thông tin)
cpuinfo = run_cmd("cat /proc/cpuinfo")
model_name = "Không xác định"
for line in cpuinfo.splitlines():
    if "model name" in line:
        model_name = line.split(":")[-1].strip()
        break
print(f"Model: {model_name}")

# Số nhân / luồng qua psutil
print(f"Số nhân vật lý: {psutil.cpu_count(logical=False)}")
print(f"Số luồng logic: {psutil.cpu_count(logical=True)}")

# Tần số tối đa: thử đọc từ sysfs (WSL thường có)
max_freq = run_cmd("cat /sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq")
if max_freq and max_freq.isdigit():
    max_freq_mhz = int(max_freq) // 1000
    print(f"Tần số tối đa (từ kernel): {max_freq_mhz} MHz")
else:
    # Fallback dùng lscpu
    lscpu = run_cmd("lscpu")
    for line in lscpu.splitlines():
        if "CPU max MHz" in line:
            mhz = line.split(":")[-1].strip()
            print(f"Tần số tối đa (lscpu): {mhz} MHz")
            break
    else:
        print("Tần số tối đa: không lấy được (thường là 3200-4400 MHz với Ryzen 7)")

# --- RAM ---
print("\n--- RAM ---")
mem = psutil.virtual_memory()
print(f"Tổng RAM: {mem.total / (1024**3):.1f} GB")
print(f"RAM khả dụng: {mem.available / (1024**3):.1f} GB")

# --- GPU ---
print("\n--- GPU ---")
gpu_info = run_cmd("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader")
if gpu_info and "failed" not in gpu_info.lower():
    for line in gpu_info.splitlines():
        if line:
            parts = line.split(", ")
            if len(parts) >= 2:
                name, vram = parts[0], parts[1]
                print(f"GPU: {name}")
                print(f"VRAM: {vram}")
else:
    print("Không tìm thấy GPU NVIDIA hoặc chưa cài driver.")

# --- CUDA ---
print("\n--- CUDA ---")
cuda_ver = run_cmd("nvcc --version")
if cuda_ver:
    for line in cuda_ver.splitlines():
        if "release" in line:
            print(f"CUDA Toolkit: {line.strip()}")
            break
else:
    print("nvcc chưa được cài đặt hoặc không có trong PATH")

# --- Driver NVIDIA ---
driver_ver = run_cmd("nvidia-smi --query-gpu=driver_version --format=csv,noheader")
if driver_ver and "failed" not in driver_ver.lower():
    print(f"NVIDIA Driver: {driver_ver}")

print("\n" + "=" * 60)
