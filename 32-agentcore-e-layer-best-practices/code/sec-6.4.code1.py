# stm agent-pack · 来源：§6.4（核心代码：pinner 的页面锁定循环（通用示意实现））
# 节选：否 · 完整版：- · parse_ok：true
import os, mmap, time, json, sys
MANIFEST, DEADLINE_S, MAX_BYTES, CHUNK = "/opt/app/pin-manifest.txt", 5.0, 128 << 20, 256 << 10

def pin(paths, deadline):
    maps, total, buf = [], 0, bytearray(CHUNK)        # ① 复用一个 buffer
    for p in paths:
        if time.monotonic() >= deadline: break         # ② 期限到了就停
        try: fd = os.open(p, os.O_RDONLY | os.O_CLOEXEC)
        except OSError: continue
        try:
            size = os.fstat(fd).st_size
            if size == 0 or total + size > MAX_BYTES: continue  # ③ 超限跳过
            off = 0
            while off < size:
                n = os.preadv(fd, [buf], off)          # ④ 先读进页缓存
                if n == 0: break
                off += n
            maps.append(mmap.mmap(fd, off, prot=mmap.PROT_READ,
                        flags=mmap.MAP_SHARED | mmap.MAP_POPULATE))  # ⑤ 映射住
            total += off
        except OSError: pass
        finally: os.close(fd)
    return maps, total

paths = [l for l in open(MANIFEST).read().splitlines() if l]
maps, total = pin(paths, time.monotonic() + DEADLINE_S)
print(json.dumps({"files": len(maps), "bytes": total}), flush=True)  # ⑥ 一行结果给主进程
sys.stdin.buffer.read()                                 # ⑦ 阻塞，持有映射直到被 kill
