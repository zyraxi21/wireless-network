"""HTTP 拓扑抓取、带权图构建与选路结果上报模块。"""

import requests


def fetch_topology_payload(url, region=None, timeout=5):
    """通过 HTTP GET 从 url 拉取拓扑 JSON 数据。"""
    try:
        params = {"region": region} if region is not None else None
        response = requests.get(url, params=params, timeout=timeout)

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


def weighted_topology_from_payload(payload):
    """把接口返回的 payload 转换成带权双向邻接表。"""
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


def fetch_weighted_topology(url, region=None, timeout=5):
    """一步完成：从 url 拉取拓扑数据并直接返回带权双向邻接表。

    要求：
    1. 拉取失败时返回 None；
    2. 拉取成功时返回转换后的带权双向邻接表。
    """
    data = fetch_topology_payload(url, region=region, timeout=timeout)
    return weighted_topology_from_payload(data) if data is not None else None


def report_route(url, start, end, path, total_cost, api_key=None, timeout=5):
    """通过 HTTP POST 将最优路径结果以 JSON 格式上报到 url。"""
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
