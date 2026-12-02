#!/usr/bin/env python3
"""DeployLens Python：零依赖的 PaaS 运行环境探针。"""
from __future__ import annotations
import json, os, platform, socket, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STARTED=time.time(); LOCK=threading.Lock(); REQUESTS=0
STYLE=":root{--bg:#08111f;--panel:#101c2d;--line:#263850;--text:#edf5ff;--muted:#91a4bc;--cyan:#5eead4;--blue:#60a5fa;--ok:#4ade80}*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 85% 0,#17324b 0,transparent 34%),var(--bg);color:var(--text);font-family:Inter,system-ui,sans-serif}.wrap{max-width:1080px;margin:auto;padding:64px 24px}.eyebrow{color:var(--cyan);font-size:12px;font-weight:800;letter-spacing:.18em}h1{font-size:clamp(42px,7vw,74px);margin:14px 0 12px;line-height:1}.lead{color:var(--muted);font-size:18px;line-height:1.7;max-width:720px}.status{display:inline-flex;gap:8px;align-items:center;margin:24px 0;padding:9px 13px;border:1px solid #28533e;border-radius:999px;background:#10251c;color:var(--ok);font-weight:700}.dot{width:8px;height:8px;background:var(--ok);border-radius:50%;box-shadow:0 0 12px var(--ok)}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:24px}.card{background:linear-gradient(145deg,#132238,#0e1929);border:1px solid var(--line);border-radius:16px;padding:20px}.label{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.09em}.value{font-size:20px;font-weight:750;margin-top:9px;overflow-wrap:anywhere}.actions{display:flex;gap:12px;flex-wrap:wrap;margin-top:28px}a{color:var(--blue)}.btn{padding:10px 14px;border:1px solid var(--line);border-radius:10px;text-decoration:none;background:#132238}footer{margin-top:42px;padding-top:22px;border-top:1px solid var(--line);color:var(--muted);font-size:13px}@media(max-width:760px){.grid{grid-template-columns:1fr 1fr}}@media(max-width:480px){.grid{grid-template-columns:1fr}}"

def cgroup_memory():
    for path in ("/sys/fs/cgroup/memory.max","/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            raw=open(path,encoding="utf-8").read().strip()
            if raw!="max":
                value=int(raw)
                if value < 1<<60: return value
        except (OSError,ValueError): pass
    return None

def safe_info():
    memory=cgroup_memory()
    return {
      "app":"DeployLens Python","status":"ok","runtime":f"Python {platform.python_version()}",
      "architecture":platform.machine(),"cpu_visible":os.cpu_count(),
      "memory_limit_mb":round(memory/1024/1024) if memory else None,
      "instance":socket.gethostname()[:12],"region":os.getenv("REGION") or os.getenv("FLY_REGION") or "未公开",
      "started_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime(STARTED)),
      "uptime_seconds":round(time.time()-STARTED,1),"requests_served":REQUESTS,
      "test_message":os.getenv("TEST_MESSAGE","环境变量未设置")
    }

def storage_test():
    path=os.path.join(tempfile.gettempdir(),"deploylens-probe.txt")
    try:
        payload=f"ok:{time.time()}"; open(path,"w",encoding="utf-8").write(payload)
        return {"writable":open(path,encoding="utf-8").read()==payload,"path":tempfile.gettempdir()}
    except OSError as exc: return {"writable":False,"error":type(exc).__name__}

def page(info):
    cards="".join(f'<div class="card"><div class="label">{k.replace("_"," ")}</div><div class="value">{v if v is not None else "未检测到"}</div></div>' for k,v in [
      ("Runtime",info["runtime"]),("Architecture",info["architecture"]),("CPU visible",info["cpu_visible"]),
      ("Memory limit",f'{info["memory_limit_mb"]} MB' if info["memory_limit_mb"] else None),("Region",info["region"]),
      ("Uptime",f'{info["uptime_seconds"]} 秒'),("Requests",info["requests_served"]),("Instance",info["instance"]),
      ("Test message",info["test_message"])])
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DeployLens · Python</title><style>{STYLE}</style></head><body><main class="wrap"><div class="eyebrow">DEPLOYLENS · PYTHON</div><h1>这台云主机，<br>到底给了什么？</h1><p class="lead">统一的 PaaS 环境体检页面：运行时、资源限制、冷启动、临时磁盘与健康状态。</p><div class="status"><span class="dot"></span>服务运行正常</div><section class="grid">{cards}</section><div class="actions"><a class="btn" href="/healthz">健康检查</a><a class="btn" href="/api/info">JSON 信息</a><a class="btn" href="/api/storage">磁盘测试</a></div><footer>DeployLens · 安全模式只展示白名单信息，不输出密钥和完整环境变量。</footer></main></body></html>'''

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global REQUESTS
        with LOCK: REQUESTS+=1
        if self.path=="/healthz": return self.send_json({"status":"ok"},200)
        if self.path=="/api/info": return self.send_json(safe_info(),200)
        if self.path=="/api/storage": return self.send_json(storage_test(),200)
        if self.path=="/":
            body=page(safe_info()).encode(); self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body); return
        self.send_json({"error":"not found"},404)
    def send_json(self,data,status):
        body=json.dumps(data,ensure_ascii=False,indent=2).encode(); self.send_response(status); self.send_header("Content-Type","application/json; charset=utf-8"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self,fmt,*args): print(f"[http] {self.address_string()} {fmt%args}")

if __name__=="__main__":
    port=int(os.getenv("PORT","8080")); print(f"DeployLens Python listening on :{port}"); ThreadingHTTPServer(("0.0.0.0",port),Handler).serve_forever()
