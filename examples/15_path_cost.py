"""练习 15：计算一条路径的总时延。"""


def path_cost(graph, path):
    """计算路径 path 的总时延。

    graph 是带权邻接表：graph[u][v] = 边 u—v 的时延。
    path 是节点列表，例如 ["A", "B", "D"]。

    要求：
    1. 返回路径上所有边的时延之和；
    2. 若路径中某条边在 graph 里不存在，返回 None；
    3. 只有一个节点（没有边）时，总时延为 0。
    """
    result = 0
    previous = None
    if not path:
        return None

    for node in path:
        if node not in graph:
            return None

        if previous is not None:
            if node not in graph[previous]:
                return None

            result += graph[previous][node]

        previous = node

    return result


if __name__ == "__main__":
    graph = {
        "A": {"B": 10, "C": 1},
        "B": {"A": 10, "D": 10},
        "C": {"A": 1, "E": 1},
        "D": {"B": 10, "E": 1},
        "E": {"C": 1, "D": 1},
    }

    print(path_cost(graph, ["A", "B", "D"]))  # 期望 20
    print(path_cost(graph, ["A", "C", "E", "D"]))  # 期望 3
    print(path_cost(graph, ["A", "D"]))  # 期望 None（无直连边）
    print(path_cost(graph, ["A"]))  # 期望 0（只有起点）
