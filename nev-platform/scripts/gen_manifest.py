# -*- coding: utf-8 -*-
import os, json, datetime

# 默认按脚本位置推算仓库内 nev-platform/ 目录，可用环境变量覆盖。
ROOT = os.environ.get("NEV_PLATFORM_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW  = os.path.join(ROOT, "data", "raw", "UNComtrade源")

def walk(d):
    out = []
    for dp, _, fns in os.walk(d):
        for fn in fns:
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, ROOT)
            try:
                sz = os.path.getsize(p)
            except OSError:
                sz = -1
            out.append({"path": rel, "size": sz})
    out.sort(key=lambda x: x["path"])
    return out

files = walk(RAW)
total = sum(f["size"] for f in files if f["size"] >= 0)
manifest = {
    "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
    "root": "nev-platform",
    "raw_domain": "UNComtrade源",
    "file_count": len(files),
    "total_bytes": total,
    "total_human": f"{total/1024/1024/1024:.2f} GB",
    "files": files,
}
with open(os.path.join(ROOT, "data", "raw", "manifest.json"), "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)
print(f"files={len(files)} total={manifest['total_human']}")
for sub in ["UNComtrade","存储","全行业"]:
    n = sum(1 for x in files if x["path"].split("/")[3]==sub)
    print(f"  {sub}: {n} 个文件")
