---
title: "V2 冷启动：将冷启动所需文件保留在快照中（page pin）"
type: task
id: agentcore-e-layer-best-practices.s6.recipe.v2-page-pin
chapter: s6
basis: recommendation
tags: [task, volatile]
source: ["§6.4"]
---

# <a id="agentcore-e-layer-best-practices.s6.recipe.v2-page-pin"></a>V2 冷启动：将冷启动所需文件保留在快照中（page pin）
`建议` `易变：使用前复核` · 来源：§6.4（从 Demo 到 10 万用户：AgentC…） · 素材核对于 2026-10-28
相关：缓解：[V2 快照恢复后首次挂载慢（冷读文件）](../pitfalls/v2-first-mount-slow.md#agentcore-e-layer-best-practices.s6.pitfall.v2-first-mount-slow)、使用：[page pin](../concepts/page-pin.md#agentcore-e-layer-best-practices.s6.concept.page-pin)、缓解：[每用户 AP 的冷启动耗时：broker 中位数 218 ms，mount 中位数 0.94 s](../reference/metric.md#agentcore-e-layer-best-practices.s6.claim.per-user-ap-cold-start-latency) · 代码：[sec-6.4.code1.py](../code/sec-6.4.code1.py) · 被引用于：[V2 只看 /ping 的 HTTP 200，返回 503 挡不住快照](../reference/behavior.md#agentcore-e-layer-best-practices.s6.claim.v2-ready-http-200-only)、[page pin 的局限：保不住目录项和 inode，仍有 1.7–3.4 s IO wait](../reference/limit.md#agentcore-e-layer-best-practices.s6.claim.page-pin-limits)、[被锁定的文件不能在锁定之后被替换（sed -i 会换 inode）](../pitfalls/pinned-file-replaced.md#agentcore-e-layer-best-practices.s6.pitfall.pinned-file-replaced) · 章节：[6 有状态的 Agent 和无状态的 Runtime](../topics/s6.md)
<!-- unit: agentcore-e-layer-best-practices.s6.recipe.v2-page-pin,agentcore-e-layer-best-practices.s6.pitfall.v2-first-mount-slow,agentcore-e-layer-best-practices.s6.concept.page-pin,agentcore-e-layer-best-practices.s6.claim.per-user-ap-cold-start-latency,agentcore-e-layer-best-practices.s6.claim.page-pin-measured-effect render: paraphrase -->
**目标**：让首个请求要执行的程序和要读的文件内容随内存进入 V2 快照，恢复后挂载、执行工具时直接命中内存。这是自建方案，也是推荐做法。

**步骤**：
1. 构建时生成清单：Dockerfile 的最后一步在成品镜像里探测首个请求要读的文件，写成清单。来源包括：要执行的程序和它的解释器；用程序自己的解释器跑 import 探针读 sys.modules；对所有 ELF 跑 ldd；用 strace 或 fanotify 实测追踪，补上运行时才打开的配置文件和 CA 证书；最后按 inode 去重。注意：必须在成品镜像里探测，同一套代码打的不同基础镜像（例如 AL2023 和 Debian）解释器版本、库路径都不一样，手写的清单很快过时。
2. 开端口之前拉起 pinner：主进程在开始监听 8080 之前启动 pinner，最多等几秒。注意：pin 是尽力而为，清单不存在或 pinner 出错只打 WARNING，照常开端口。
3. pinner 页面锁定：对清单里的每个文件，先用 preadv 读进页缓存，再用 mmap(MAP_SHARED | MAP_POPULATE) 映射，然后一直阻塞，持有这些映射。注意：设一个总量上限（例如 128 MB）和一个期限（例如 5 秒）；复用一个 buffer（每次新建 buffer 的话，释放掉的堆内存也会进快照）；超限的文件整个跳过，不做部分锁定；先读一遍，磁盘错误表现为普通的 OSError，可以捕获后跳过。
4. 开端口，/ping 返回 200，平台判定 ready。注意：端口不开，平台就不会判定 ready、不会打快照。
5. 平台打快照：页缓存被清空，pinner 映射着的页留下来，随内存进入快照。
6. 首个请求命中内存：pinner 也在快照里，恢复后挂载、执行工具时读到的文件内容直接命中内存。
7. 用完释放：首次挂载结束后（成功或失败都一样，放在 finally 里），主进程 kill pinner，映射随进程释放。注意：主进程 kill 它，或主进程退出导致 stdin 关闭，pinner 才结束。

**产出**：pinner 在 stdout 输出一行 JSON（files、bytes）给主进程。

**怎么验证**：在测试 Runtime 上追踪一次冷启动，和清单逐行对比（清单里漏掉的文件照样冷读）；pinner 的 stdout 只输出一行 JSON，主进程把其他内容都当作 pin 失败。

## 代码与验证

### 步骤 3 · [sec-6.4.code1.py](../code/sec-6.4.code1.py) 第 1–28 行

```python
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
```

- 验证：[page pin 实测效果：首次挂载冷读量和耗时大幅下降](../reference/metric.md#agentcore-e-layer-best-practices.s6.claim.page-pin-measured-effect)
