"""练习 19：通过 HTTP 拉取拓扑数据，并构建带权双向邻接表。"""

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import requests


def fetch_topology_payload(url, region=None, timeout=5):
    """通过 HTTP GET 从 url 拉取拓扑 JSON 数据。

    要求：
    1. 若 region 不为 None，将其作为查询参数 region 传给接口；
    2. 请求必须设置超时时间 timeout；
    3. 仅当状态码正常且响应体是合法 JSON 时，返回解析后的字典；
    4. 发生网络错误、超时、非 2xx 状态码或 JSON 解析失败时，返回 None。
    """
    try:
        params = {"region": region} if region is not None else None
        response = requests.get(url, params=params, timeout=timeout)
        
        response.raise_for_status()
        data = response.json()
        return data

    except requests.exceptions.Timeout as error:
        print("请求超时：", error)
        return None

    except requests.exceptions.HTTPError as error:
        print("状态码不正常：", error)
        return None

    except requests.exceptions.JSONDecodeError as error:
        print("JSON 格式错误：", error)
        return None

    except requests.RequestException as error:
        print("访问接口失败：", error)
        return None


def weighted_topology_from_payload(payload):
    """把接口返回的 payload 转换成带权双向邻接表。

    payload 形状示例：
        {
            "region": "main",
            "network": {
                "nodes": ["A", "B", "C"],
                "links": [
                    {"source": "A", "target": "B", "latency_ms": 10},
                ],
            },
        }

    返回形状示例：
        {
            "A": {"B": 10},
            "B": {"A": 10},
            "C": {},
        }

    要求：
    1. 所有在 "nodes" 里的节点都要出现在结果中，无邻居时值为空字典 {}；
    2. 每条链路是双向的，source 和 target 两边都要记录时延；
    3. 跳过以下脏数据：
       - source 或 target 不在 "nodes" 中；
       - 自环（source == target）；
       - latency_ms 小于 0（0 是合法的）；
    4. 若同一对节点之间出现多条链路，保留时延更小的那一条。
    """
    network = {}
    for node in payload["network"]["nodes"]:
        network[node] = {}
    links = payload["network"]["links"]
    for link in links:
        source = link["source"]
        target = link["target"]
        latency = link["latency_ms"]
        if (
            source in network
            and target in network
            and source != target
            and latency >= 0
        ):
            if target not in network[source] or latency < network[source][target]:
                network[source][target] = latency
            if source not in network[target] or latency < network[target][source]:
                network[target][source] = latency
    return network


# ================================================================
# 以下为本地测试用模拟服务器与测试用例（不用修改）
# ================================================================
_TEST_PAYLOADS = {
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
    "dirty": {
        "region": "dirty",
        "network": {
            "nodes": ["A", "B", "C", "F"],
            "links": [
                {"source": "A", "target": "B", "latency_ms": 12},
                {"source": "B", "target": "A", "latency_ms": 4},
                {"source": "A", "target": "B", "latency_ms": 8},
                {"source": "A", "target": "A", "latency_ms": 1},
                {"source": "A", "target": "C", "latency_ms": -5},
                {"source": "A", "target": "Z", "latency_ms": 2},
                {"source": "B", "target": "C", "latency_ms": 0},
            ],
        },
    },
}


class _TestHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send(self, status, content_type, body):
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
            payload = _TEST_PAYLOADS.get(region)
            if payload is None:
                self._send(404, "application/json", b'{"error": "unknown region"}')
                return
            body = json.dumps(payload).encode("utf-8")
            self._send(200, "application/json", body)
        elif parsed.path == "/bad-json":
            self._send(200, "text/plain", b"not valid json")
        elif parsed.path == "/error":
            self._send(500, "text/plain", b"Internal Server Error")
        elif parsed.path == "/slow":
            time.sleep(1.0)
            self._send(200, "application/json", b'{"status": "ok"}')
        else:
            self._send(404, "text/plain", b"Not Found")


def _start_test_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _TestHandler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    return server, f"http://{host}:{port}"


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from routing import find_lowest_latency_path

    server, base_url = _start_test_server()
    try:
        # 1. 测试 HTTP 拉取（正常、带参数、404、500、坏 JSON、超时）
        main_payload = fetch_topology_payload(f"{base_url}/topology")
        backup_payload = fetch_topology_payload(f"{base_url}/topology", region="backup")
        dirty_payload = fetch_topology_payload(f"{base_url}/topology", region="dirty")

        print("main region:", main_payload and main_payload["region"])  # 期望 main
        print(
            "backup region:", backup_payload and backup_payload["region"]
        )  # 期望 backup
        print(
            "404:", fetch_topology_payload(f"{base_url}/topology", region="nope")
        )  # 期望 None
        print("500:", fetch_topology_payload(f"{base_url}/error"))  # 期望 None
        print("坏 JSON:", fetch_topology_payload(f"{base_url}/bad-json"))  # 期望 None
        print(
            "超时:", fetch_topology_payload(f"{base_url}/slow", timeout=0.3)
        )  # 期望 None

        # 2. 测试构建带权双向邻接表 + 接上阶段 2 的 Dijkstra 选路
        if main_payload is not None:
            main_graph = weighted_topology_from_payload(main_payload)
            print("main 带权图:", main_graph)
            print("A -> D 最优路:", find_lowest_latency_path(main_graph, "A", "D"))
            # 期望 (['A', 'C', 'E', 'D'], 3)

        if dirty_payload is not None:
            dirty_graph = weighted_topology_from_payload(dirty_payload)
            print("dirty 带权图:", dirty_graph)
            # 期望 {'A': {'B': 4}, 'B': {'A': 4, 'C': 0}, 'C': {'B': 0}, 'F': {}}
    finally:
        server.shutdown()
        server.server_close()
