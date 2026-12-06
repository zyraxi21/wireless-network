import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from topology import connect, disconnect
from routing import find_shortest_path, find_path_dfs, find_lowest_latency_path
from simulation import simulate
from fetcher import (
    fetch_topology_payload,
    weighted_topology_from_payload,
    fetch_weighted_topology,
    report_route,
)
from main import run_remote_routing
import pytest


def create_network():
    """创建一个新的网络拓扑"""
    return {
        "A": ["B", "C"],
        "B": ["A", "D"],
        "C": ["A", "D"],
        "D": ["B", "C", "E"],
        "E": ["D"],
        "F": [],
    }


def test_connect_new_link():
    """测试新连接能否正常建立"""
    network = create_network()

    connect(network, "A", "F")
    connect(network, "A", "F")

    assert network["A"].count("F") == 1
    assert network["F"].count("A") == 1


def test_duplicate_connection():
    """测试重复建立相同链路，不会产生重复邻居"""
    network = create_network()

    connect(network, "A", "B")

    assert network["A"].count("B") == 1
    assert network["B"].count("A") == 1


def test_disconnect_twice():
    """测试连续断开两次相同链路，不会报错"""
    network2 = create_network()
    disconnect(network2, "A", "B")
    disconnect(network2, "A", "B")
    assert network2["A"] == ["C"]
    assert network2["B"] == ["D"]


def test_shortest_path():
    """测试正常可达、不可达和起终点相同的情况"""
    # 测试正常可达
    network = create_network()
    assert find_shortest_path(network, "A", "E") == ["A", "B", "D", "E"]

    # 测试不可达节点
    network4 = create_network()
    assert find_shortest_path(network4, "A", "F") is None

    # 测试起终点相同
    network3 = create_network()
    assert find_shortest_path(network3, "A", "A") == ["A"]


def test_simulation():
    """验证四次网络事件发生后的完整 history"""
    changes = [
        ("disconnect", "B", "D"),
        ("disconnect", "D", "E"),
        ("connect", "D", "F"),
        ("connect", "F", "E"),
    ]

    assert simulate(create_network(), changes, "A", "E") == [
        ("initial", ["A", "B", "D", "E"], 3),
        ("disconnect", ["A", "C", "D", "E"], 3),
        ("disconnect", None, None),
        ("connect", None, None),
        ("connect", ["A", "C", "D", "F", "E"], 4),
    ]

    assert simulate(create_network(), changes, "A", "A") == [
        ("initial", ["A"], 0),
        ("disconnect", ["A"], 0),
        ("disconnect", ["A"], 0),
        ("connect", ["A"], 0),
        ("connect", ["A"], 0),
    ]

    assert simulate(create_network(), changes, "E", "E") == [
        ("initial", ["E"], 0),
        ("disconnect", ["E"], 0),
        ("disconnect", ["E"], 0),
        ("connect", ["E"], 0),
        ("connect", ["E"], 0),
    ]

    assert simulate(create_network(), [], "A", "E") == [
        ("initial", ["A", "B", "D", "E"], 3)
    ]


def test_invalid_event():
    """验证遇到 "shutdown" 这样的未知事件时，会抛出 ValueError"""
    with pytest.raises(ValueError, match="未知事件类型"):
        simulate(create_network(), [("shutdown", "E", "F")], "A", "E")


def test_path_dfs():
    """测试正常可达、不可达和起终点相同的情况。"""
    # 测试正常可达
    network = create_network()
    assert find_path_dfs(network, "A", "E") == ["A", "B", "D", "E"]

    # 测试不可达节点
    network4 = create_network()
    assert find_path_dfs(network4, "A", "F") is None

    # 测试起终点相同
    network3 = create_network()
    assert find_path_dfs(network3, "A", "A") == ["A"]

    # 测试不存在的节点
    with pytest.raises(ValueError, match="节点不存在"):
        find_path_dfs(network, "A", "G")


def test_dfs_backtracking():
    """测试 DFS 算法是否正确回溯"""
    network = {
        "A": ["B", "C"],
        "B": ["A", "D"],
        "C": ["A", "E"],
        "D": ["B"],
        "E": ["C"],
    }

    assert find_path_dfs(network, "A", "E") == ["A", "C", "E"]


def test_lowest_latency_path():
    """测试 Dijkstra 最小总时延选路（正常可达、松弛覆盖、0 权边、不可达、起终点相同、节点不存在）"""
    graph = {
        "A": {"B": 10, "C": 1},
        "B": {"A": 10, "D": 10},
        "C": {"A": 1, "E": 1},
        "D": {"B": 10, "E": 1},
        "E": {"C": 1, "D": 1},
        "F": {},
    }

    assert find_lowest_latency_path(graph, "A", "D") == (["A", "C", "E", "D"], 3)
    assert find_lowest_latency_path(graph, "A", "F") is None
    assert find_lowest_latency_path(graph, "A", "A") == (["A"], 0)
    assert find_lowest_latency_path(graph, "F", "F") == (["F"], 0)
    assert find_lowest_latency_path(graph, "A", "Z") is None
    assert find_lowest_latency_path(graph, "Z", "Z") is None

    relax_graph = {
        "A": {"B": 2, "C": 3},
        "B": {"A": 2, "D": 10},
        "C": {"A": 3, "D": 1},
        "D": {"B": 10, "C": 1},
    }
    assert find_lowest_latency_path(relax_graph, "A", "D") == (["A", "C", "D"], 4)

    zero_graph = {
        "A": {"B": 10, "C": 1},
        "B": {"A": 10, "D": 10},
        "C": {"A": 1, "E": 0},
        "D": {"B": 10, "E": 1},
        "E": {"C": 0, "D": 1},
    }
    assert find_lowest_latency_path(zero_graph, "A", "D") == (["A", "C", "E", "D"], 2)


def test_weighted_topology_from_payload():
    """测试带权双向邻接表构建与脏数据过滤"""
    payload = {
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
    }

    assert weighted_topology_from_payload(payload) == {
        "A": {"B": 4},
        "B": {"A": 4, "C": 0},
        "C": {"B": 0},
        "F": {},
    }


def test_fetcher_http_get_and_post():
    """测试 HTTP 拉取带权拓扑、异常兜底、接 Dijkstra 选路以及 POST 上报"""
    api_key = "test-secret"
    saved_routes = []
    payloads = {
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
                "nodes": ["A", "B"],
                "links": [{"source": "A", "target": "B", "latency_ms": 5}],
            },
        },
    }

    class Handler(BaseHTTPRequestHandler):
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
                data = payloads.get(region)
                if data is None:
                    self._send(404, "application/json", b'{"error": "unknown region"}')
                    return
                self._send(200, "application/json", json.dumps(data).encode("utf-8"))
            elif parsed.path == "/bad-json":
                self._send(200, "text/plain", b"not json")
            elif parsed.path == "/error":
                self._send(500, "text/plain", b"server error")
            elif parsed.path == "/slow":
                time.sleep(0.8)
                self._send(200, "application/json", b'{"status": "ok"}')
            else:
                self._send(404, "text/plain", b"not found")

        def do_POST(self):
            if self.path == "/slow":
                time.sleep(0.8)
                self._send(200, "application/json", b'{"status": "ok"}')
                return
            if self.path != "/routes":
                self._send(404, "application/json", b'{"error": "not found"}')
                return
            if self.headers.get("X-API-Key") != api_key:
                self._send(401, "application/json", b'{"error": "unauthorized"}')
                return
            if not self.headers.get("Content-Type", "").startswith("application/json"):
                self._send(415, "application/json", b'{"error": "bad content-type"}')
                return
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            saved_routes.append(body)
            resp = {"id": len(saved_routes), "status": "created", "route": body}
            self._send(201, "application/json", json.dumps(resp).encode("utf-8"))

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    host, port = server.server_address
    base_url = f"http://{host}:{port}"

    try:
        # 1. GET 拉取与异常处理
        assert fetch_topology_payload(f"{base_url}/topology")["region"] == "main"
        assert (
            fetch_topology_payload(f"{base_url}/topology", region="backup")["region"]
            == "backup"
        )
        assert fetch_topology_payload(f"{base_url}/topology", region="nope") is None
        assert fetch_topology_payload(f"{base_url}/error") is None
        assert fetch_topology_payload(f"{base_url}/bad-json") is None
        assert fetch_topology_payload(f"{base_url}/slow", timeout=0.2) is None

        # 2. 一步拉取带权拓扑 + 接 Dijkstra 选路
        graph = fetch_weighted_topology(f"{base_url}/topology")
        assert graph is not None
        path, total_cost = find_lowest_latency_path(graph, "A", "D")
        assert (path, total_cost) == (["A", "C", "E", "D"], 3)
        assert fetch_weighted_topology(f"{base_url}/topology", region="nope") is None

        # 3. POST 上报与鉴权
        created = report_route(
            f"{base_url}/routes", "A", "D", path, total_cost, api_key=api_key
        )
        assert created == {
            "id": 1,
            "status": "created",
            "route": {
                "start": "A",
                "end": "D",
                "path": ["A", "C", "E", "D"],
                "total_cost": 3,
            },
        }
        assert report_route(f"{base_url}/routes", "A", "D", path, total_cost) is None
        assert (
            report_route(
                f"{base_url}/routes", "A", "D", path, total_cost, api_key="wrong"
            )
            is None
        )
        assert (
            report_route(
                f"{base_url}/slow",
                "A",
                "D",
                path,
                total_cost,
                api_key=api_key,
                timeout=0.2,
            )
            is None
        )
        assert len(saved_routes) == 1

        # 4. 串起 main.py：远端拉取 -> 选路 -> 按需上报
        assert run_remote_routing(
            f"{base_url}/topology",
            "A",
            "D",
            report_url=f"{base_url}/routes",
            api_key=api_key,
        ) == (["A", "C", "E", "D"], 3)
        assert len(saved_routes) == 2
        assert run_remote_routing(f"{base_url}/topology", "A", "Z") is None
        assert (
            run_remote_routing(f"{base_url}/topology", "A", "D", region="nope") is None
        )
    finally:
        server.shutdown()
        server.server_close()


# # 测试断开某条链路后，能否找到替代路径。
# network5 = create_network()
# assert find_shortest_path(network5, "A", "D") == ["A", "B", "D"]
# disconnect(network5, "A", "B")
# assert find_shortest_path(network5, "A", "D") == ["A", "C", "D"]

# # 测试建立 D—F 后能否找到 A 到 F 的最短路径
# network6 = create_network()
# connect(network6, "D", "F")

# assert network6["D"].count("F") == 1
# assert network6["F"].count("D") == 1
# assert find_shortest_path(network6, "A", "F") == ["A", "B", "D", "F"]
