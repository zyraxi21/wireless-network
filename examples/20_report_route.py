"""练习 20：通过 HTTP POST + 请求头鉴权，把选路结果上报给服务端。"""

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests


def report_route(url, start, end, path, total_cost, api_key=None, timeout=5):
    """通过 HTTP POST 将最优路径结果以 JSON 格式上报到 url。

    发送的 JSON 请求体格式：
        {
            "start": start,
            "end": end,
            "path": path,
            "total_cost": total_cost,
        }

    要求：
    1. 使用 JSON 格式提交上述字段；
    2. 若 api_key 不为 None，在请求头中携带 X-API-Key；
    3. 请求必须设置超时时间 timeout；
    4. 上报成功（2xx 且响应体为合法 JSON）时，返回解析后的响应字典；
    5. 发生网络错误、超时、非 2xx 状态码或响应 JSON 解析失败时，返回 None。
    """
    try:
        headers = {"X-API-Key": api_key} if api_key is not None else None

        response = requests.post(
            url,
            json={
                "start": start,
                "end": end,
                "path": path,
                "total_cost": total_cost,
            },
            headers=headers,
            timeout=timeout,
        )

        response.raise_for_status()

        data = response.json()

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

    else:
        return data


# ================================================================
# 以下为本地测试用模拟服务器与测试用例（不用修改）
# ================================================================
_API_KEY = "wireless-secret"
_SAVED_ROUTES = []


class _RouteReportHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            pass

    def do_POST(self):
        if self.path == "/slow":
            time.sleep(1.0)
            self._send_json(200, {"status": "ok"})
            return

        if self.path != "/routes":
            self._send_json(404, {"error": "not found"})
            return

        # 1. 校验请求头中的 API Key
        if self.headers.get("X-API-Key") != _API_KEY:
            self._send_json(401, {"error": "unauthorized"})
            return

        # 2. 校验 Content-Type 是否为 JSON
        content_type = self.headers.get("Content-Type", "")
        if not content_type.startswith("application/json"):
            self._send_json(415, {"error": "content-type must be application/json"})
            return

        # 3. 读取并校验 JSON 请求体
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length).decode("utf-8")
        try:
            payload = json.loads(raw_body)
        except json.JSONDecodeError:
            self._send_json(400, {"error": "invalid json"})
            return

        required = {"start", "end", "path", "total_cost"}
        if not isinstance(payload, dict) or not required.issubset(payload.keys()):
            self._send_json(400, {"error": "missing fields"})
            return

        _SAVED_ROUTES.append(payload)
        self._send_json(
            201,
            {
                "id": len(_SAVED_ROUTES),
                "status": "created",
                "route": payload,
            },
        )


def _start_test_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _RouteReportHandler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    return server, f"http://{host}:{port}"


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from routing import find_lowest_latency_path

    graph = {
        "A": {"B": 10, "C": 1},
        "B": {"A": 10, "D": 10},
        "C": {"A": 1, "E": 1},
        "D": {"B": 10, "E": 1},
        "E": {"C": 1, "D": 1},
    }
    path, total_cost = find_lowest_latency_path(graph, "A", "D")

    server, base_url = _start_test_server()
    try:
        # 1. 正常带密钥上报（服务端返回 201 Created）
        ok = report_route(
            f"{base_url}/routes",
            "A",
            "D",
            path,
            total_cost,
            api_key=_API_KEY,
        )
        print("正常上报:", ok)
        # 期望 {'id': 1, 'status': 'created', 'route': {'start': 'A', 'end': 'D', 'path': ['A', 'C', 'E', 'D'], 'total_cost': 3}}

        # 2. 没带密钥 -> 401
        no_key = report_route(f"{base_url}/routes", "A", "D", path, total_cost)
        print("未带密钥(401):", no_key)  # 期望 None

        # 3. 密钥错误 -> 401
        bad_key = report_route(
            f"{base_url}/routes", "A", "D", path, total_cost, api_key="wrong"
        )
        print("密钥错误(401):", bad_key)  # 期望 None

        # 4. 超时 -> None
        slow = report_route(
            f"{base_url}/slow",
            "A",
            "D",
            path,
            total_cost,
            api_key=_API_KEY,
            timeout=0.3,
        )
        print("超时:", slow)  # 期望 None

        # 5. 服务不可达 -> None
        unreachable = report_route(
            "http://127.0.0.1:1/routes",
            "A",
            "D",
            path,
            total_cost,
            api_key=_API_KEY,
            timeout=1,
        )
        print("不可达:", unreachable)  # 期望 None

        print("服务端实际收到的记录数:", len(_SAVED_ROUTES))  # 期望 1
    finally:
        server.shutdown()
        server.server_close()
