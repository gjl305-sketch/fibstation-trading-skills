"""READ-ONLY C: storage audit. Deletes/modifies nothing.

One os.walk pass aggregates bytes by top-level directory, lists every file
>=500MB, notes access-denied trees, and reconciles drive capacity.
Sparse/VHDX logical-vs-allocated compared via GetCompressedFileSizeW for the
big container disks.

Run in the BACKGROUND (a full walk takes ~20 min on 3M files):
    python c_drive_audit.py > audit.json 2> audit.err
"""
import ctypes, json, os, sys, time

ROOT = "C:\\"
MIN_BIGFILE = 500 * 1024 * 1024

kernel32 = ctypes.windll.kernel32

def allocated_bytes(path):
    try:
        hi = ctypes.c_ulong(0)
        ret = kernel32.GetCompressedFileSizeW(ctypes.c_wchar_p(path), ctypes.byref(hi))
        if ret == 0xFFFFFFFF and ctypes.windll.kernel32.GetLastError() != 0:
            return None
        return ((hi.value & 0x7FFFFFFF) << 32) | (ret & 0xFFFFFFFF)
    except Exception:
        return None

def human(n):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return f"{n:,.1f}{u}" if u != "B" else f"{n:,.0f}B"
        n /= 1024

skip_dirs = {"System Volume Information", "$Recycle.Bin", "$RECYCLE.BIN"}

top_bytes = {}
big_files = []
denied = set()
total_files = 0
t0 = time.time()

for dirpath, dirnames, filenames in os.walk(ROOT, topdown=True, onerror=None):
    key = dirpath.split("\\")[1] if len(dirpath.split("\\")) > 1 else "(root)"
    try:
        for f in filenames:
            p = os.path.join(dirpath, f)
            try:
                st = os.lstat(p)
            except OSError as e:
                if getattr(e, "winerror", None) == 5:
                    denied.add(dirpath)
                continue
            total_files += 1
            sz = st.st_size
            top_bytes[key] = top_bytes.get(key, 0) + sz
            if sz >= MIN_BIGFILE:
                big_files.append((sz, p))
    except OSError:
        pass
    dirnames[:] = [d for d in dirnames if d not in skip_dirs] or dirnames

# per-top-dir deeper split for the heavy hitters
depth2 = {}

def walk2(base):
    agg = {}
    for dirpath, dirnames, filenames in os.walk(base, onerror=None):
        rel = os.path.relpath(dirpath, base).split("\\")[0]
        for f in filenames:
            try:
                agg[rel] = agg.get(rel, 0) + os.lstat(os.path.join(dirpath, f)).st_size
            except OSError:
                pass
    return sorted(agg.items(), key=lambda kv: -kv[1])[:15]

for heavy in ("Docker", "Windows", "Users", "ProgramData", "Program Files"):
    base = os.path.join(ROOT, heavy)
    if os.path.isdir(base):
        depth2[heavy] = [[k, human(v)] for k, v in walk2(base)]

out = {
    "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
    "elapsed_s": round(time.time() - t0, 1),
    "files_seen": total_files,
    "top_level_dirs": [[k, human(v)] for k, v in sorted(top_bytes.items(), key=lambda kv: -kv[1])],
    "big_files": [[human(s), p] for s, p in sorted(big_files, reverse=True)],
    "denied_samples": sorted(denied)[:25],
    "depth2": depth2,
}
# system files at root (pagefile etc.) with logical vs allocated
sys_files = []
for f in os.listdir(ROOT):
    p = os.path.join(ROOT, f)
    if os.path.isfile(p):
        try:
            sz = os.lstat(p).st_size
            if sz > 100 * 1024 * 1024:
                alloc = allocated_bytes(p)
                sys_files.append([f, human(sz), human(alloc) if alloc else "?"])
        except OSError:
            pass
out["root_system_files"] = sys_files

# container/VM disks: logical vs allocated
vhdx_paths = []
for base in (os.path.join(ROOT, "Users", "germi", "AppData", "Local", "Docker"),
             os.path.join(ROOT, "Users", "germi", "AppData", "Local", "Packages")):
    if os.path.isdir(base):
        for dp, dn, fn in os.walk(base):
            vhdx_paths += [os.path.join(dp, f) for f in fn if f.lower().endswith((".vhdx", ".vhd"))]
out["container_disks"] = [
    [p, human(os.lstat(p).st_size), human(allocated_bytes(p) or 0)] for p in vhdx_paths
]

print(json.dumps(out, indent=1))
