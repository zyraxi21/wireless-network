from topology import connect, disconnect
from routing import find_shortest_path, find_lowest_latency_path
from fetcher import fetch_weighted_topology, report_route


def run_remote_routing(
    topology_url, start, end, region=None, report_url=None, api_key=None
):
    """从远端 HTTP 接口拉取带权拓扑、计算最小时延路径，并按需上报结果。

    要求：
    1. 拉取并构建带权拓扑；若拉取失败，返回 None；
    2. 计算从 start 到 end 的总时延最小路径；若不可达，返回 None；
    3. 若提供了 report_url（不为 None），将选路结果上报给该接口；
    4. 返回 (path, total_cost)。
    """
    network = fetch_weighted_topology(topology_url, region, 5)
    if network is None:
        return None

    path_result = find_lowest_latency_path(network, start, end)
    if path_result is None:
        return None

    path, total_cost = path_result

    if report_url is not None:
        report_route(report_url, start, end, path, total_cost, api_key, 5)

    return path, total_cost


if __name__ == "__main__":
    network = {
        "A": ["B", "C"],
        "B": ["A", "D"],
        "C": ["A", "D"],
        "D": ["B", "C", "E"],
        "E": ["D"],
        "F": [],
    }

    # 任务1：打印初始 A 到 E 的最短路径
    print(find_shortest_path(network, "A", "E"))

    # 任务2：断开 D—E，重新查找 A 到 E 的路径
    disconnect(network, "D", "E")
    print(find_shortest_path(network, "A", "E"))

    # 任务3：建立 D—F，查找 A 到 F 的路径
    connect(network, "D", "F")
    print(find_shortest_path(network, "A", "F"))

    # 任务4：断开 B—D，重新查找 A 到 F 的路径
    disconnect(network, "B", "D")
    print(find_shortest_path(network, "A", "F"))
