"""阶段 3 第 1 课（跟读）：HTTP 请求与响应，requests 怎么用。

这个文件已经全部写好，你只需要在装有 requests 的 Python 环境里运行，对照注释看输出：

    python examples\\http_demo.py

建议顺序：先完整跑一遍，再回头一节一节看，最后完成第 7 节的 3 处「跟做」小改动。
"""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import requests


def section(title):
    """打印一个醒目的分节标题，方便把输出和代码对上。"""
    print()
    print("-" * 62)
    print(title)
    print("-" * 62)


# ======================================================================
# 本地模拟 HTTP 服务器
# 它监听在 127.0.0.1 的随机端口，返回真实的 HTTP 状态码、响应头和 JSON。
# ======================================================================
TOPOLOGIES = {
    "main": {
        "region": "main",
        "network": {
            "nodes": ["A", "B", "C", "D", "E"],
            "links": [
                {"source": "A", "target": "B", "latency_ms": 10},
                {"source": "A", "target": "C", "latency_ms": 1},
                {"source": "B", "target": "D", "latency_ms": 10},
                {"source": "C", "target": "E", "latency_ms": 1},
                {"source": "E", "target": "D", "latency_ms": 1},
            ],
        },
    },
    "backup": {
        "region": "backup",
        "network": {
            "nodes": ["A", "B", "D"],
            "links": [
                {"source": "A", "target": "B", "latency_ms": 5},
                {"source": "B", "target": "D", "latency_ms": 6},
            ],
        },
    },
}


class _DemoHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        """静默服务端访问日志，避免干扰你的阅读输出。"""

    def _send_bytes(self, status, content_type, body):
        try:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            pass

    def do_GET(self):
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)

        if parsed.path == "/topology":
            region = query.get("region", ["main"])[0]
            payload = TOPOLOGIES.get(region)
            if payload is None:
                body = json.dumps({"error": f"unknown region: {region}"}).encode(
                    "utf-8"
                )
                self._send_bytes(404, "application/json; charset=utf-8", body)
                return
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send_bytes(200, "application/json; charset=utf-8", body)
        elif parsed.path == "/missing":
            body = b"<html><body>404 Not Found</body></html>"
            self._send_bytes(404, "text/html; charset=utf-8", body)
        elif parsed.path == "/error":
            body = b"Internal Server Error"
            self._send_bytes(500, "text/plain; charset=utf-8", body)
        elif parsed.path == "/slow":
            time.sleep(1.5)
            body = json.dumps({"status": "finally done"}).encode("utf-8")
            self._send_bytes(200, "application/json; charset=utf-8", body)
        else:
            self._send_bytes(404, "text/plain; charset=utf-8", b"Not Found")


def start_demo_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _DemoHandler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    return server, f"http://{host}:{port}"


server, BASE_URL = start_demo_server()


# ================================================================ 第 1 节
section("第 1 节  发一次 GET 请求，拆开看响应的 3 个部分")

resp = requests.get(f"{BASE_URL}/topology", timeout=5)

print("实际请求的 URL：", resp.url)
print("状态码：", resp.status_code)
print("响应头 Content-Type：", resp.headers["Content-Type"])
print("响应体类型：", type(resp.text))
print("响应体前 100 个字符：", resp.text[:100], "...")


# ================================================================ 第 2 节
section("第 2 节  resp.text vs resp.json()（衔接阶段 1 的 JSON）")

resp.raise_for_status()  # 好习惯：确认是 2xx 再解析
data = resp.json()  # 相当于 json.loads(resp.text)

print("resp.json() 的类型：", type(data))
print("区域：", data["region"])
print("节点列表：", data["network"]["nodes"])
print("链路条数：", len(data["network"]["links"]))

print()
for link in data["network"]["links"]:
    print(f"链路：{link["source"]} -> {link["target"]}，延迟：{link["latency_ms"]} ms")

# ================================================================ 第 3 节
section("第 3 节  用 params 传查询参数（不要手动拼 ?a=1&b=2）")

backup_resp = requests.get(
    f"{BASE_URL}/topology",
    # params={"region": "backup"},
    params={"region": "main", "debug": "1"},
    timeout=5,
)
backup_resp.raise_for_status()
backup_data = backup_resp.json()

print("requests 自动拼好的 URL：", backup_resp.url)
print("backup 区域节点：", backup_data["network"]["nodes"])


# ================================================================ 第 4 节
section("第 4 节  头号坑：404 / 500 默认不报错！")

resp_404 = requests.get(f"{BASE_URL}/missing", timeout=5)
print("请求 /missing 没抛异常，但状态码其实是：", resp_404.status_code)
print("返回的其实是 HTML：", resp_404.text)

# 演示 1：如果忘了 raise_for_status() 直接调 .json()
try:
    resp_404.json()
except requests.exceptions.JSONDecodeError as err:
    print("直接调 .json() 崩了 -> JSONDecodeError:", err)

# 演示 2：先调 raise_for_status()，第一时间拦截 4xx / 5xx
for path in ["/missing", "/error"]:
    r = requests.get(f"{BASE_URL}{path}", timeout=5)
    try:
        r.raise_for_status()
    except requests.exceptions.HTTPError as err:
        print(f"请求 {path} 被 raise_for_status() 拦住 -> HTTPError:", err)


# ================================================================ 第 5 节
section("第 5 节  第二个坑：timeout 防止程序永远卡死")

# /slow 接口会故意等 1.5 秒才回复，这里把超时设为 0.5 秒
try:
    # slow_resp = requests.get(f"{BASE_URL}/slow", timeout=0.5)
    slow_resp = requests.get(f"{BASE_URL}/slow", timeout=3)
    print("拿到慢接口响应：", slow_resp.status_code, slow_resp.json())
except requests.exceptions.Timeout:
    # print("超过 0.5 秒没响应 -> 触发 Timeout，程序不会被无限卡住！")
    print("超过 3 秒没响应 -> 触发 Timeout，程序不会被无限卡住！")


# ================================================================ 第 6 节
section("第 6 节  统一用 RequestException 兜底 + 试一次真实公网 API")

# HTTPError、Timeout、ConnectionError 都是 RequestException 的子类
try:
    public_resp = requests.get(
        "https://httpbin.org/get",
        params={"project": "wireless_network"},
        timeout=5,
    )
    public_resp.raise_for_status()
    public_data = public_resp.json()
    print("公网接口状态码：", public_resp.status_code)
    print("对方收到的查询参数 args：", public_data["args"])
except requests.RequestException as err:
    print("访问公网接口失败（可能是当前网络/代理限制，不影响本地练习）：", err)


# ================================================================ 第 7 节
section("第 7 节  跟做：改三处，再跑一次")

print("下面三件事由你来做，改完重新运行这个文件，看输出哪里变了。")
print()
print(
    "  1. 第 3 节，把 params={'region': 'backup'} 改成 {'region': 'main', 'debug': '1'}，"
)
print("     看自动拼出来的 URL 和返回的节点列表怎么变。")
print("  2. 第 5 节，把 timeout=0.5 改成 timeout=3，")
print("     看原来超时的 /slow 这次能不能正常拿到 200 和 JSON。")
print(
    "  3. 第 2 节，写一个 for 循环把 data['network']['links'] 里的每条链路和时延打印出来。"
)
print()
print("改坏了不要紧，这个文件可以随时恢复。")

section("跟读结束")
print("三个改动都做完、输出都看懂了，告诉我一声，我就给你出练习 19！")

server.server_close()
