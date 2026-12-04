import heapq


def find_shortest_path(network, start, end):
    if start == end:
        return [start]

    queue = [start]
    parent = {start: None}

    while queue:
        current = queue.pop(0)

        for neighbor in network[current]:
            if neighbor not in parent:
                queue.append(neighbor)
                parent[neighbor] = current

                if neighbor == end:
                    path = [end]
                    stopover = end
                    while stopover != start:
                        path.append(parent[stopover])
                        stopover = parent[stopover]
                    path.reverse()
                    return path

    return None


def count_path_hops(path):
    if path is None:
        return None
    return len(path) - 1


def get_hop_counts(network, start):
    queue = [start]
    visited = {start}
    distance = {start: 0}
    while queue:
        current = queue.pop(0)
        for neighbor in network[current]:
            if neighbor not in visited:
                queue.append(neighbor)
                distance[neighbor] = distance[current] + 1
                visited.add(neighbor)
    return distance


def find_path_dfs(network, start, end):
    if start not in network or end not in network:
        raise ValueError("节点不存在")

    if start == end:
        return [start]

    path = [start]
    visited = {start}

    while path and path[-1] != end:
        exist = False
        for neighbor in network[path[-1]]:
            if neighbor not in visited:
                path.append(neighbor)
                visited.add(neighbor)
                exist = True
                break

        if not exist:
            path.pop()

    if not path:
        return None

    return path


def find_lowest_latency_path(graph, start, end):
    """在带权图 graph 中查找从 start 到 end 的总时延最小路径。"""
    if start not in graph or end not in graph:
        return None
    dist = {}
    parent = {}
    path = []

    queue = []

    dist[start] = 0
    heapq.heappush(queue, (0, start))
    while queue:
        current_cost, current_node = heapq.heappop(queue)
        if dist[current_node] < current_cost:
            continue

        if current_node == end:
            while current_node in parent:
                path.append(current_node)
                current_node = parent[current_node]

            path.append(start)
            path.reverse()

            return (path, current_cost)

        if current_node in graph:
            for neighbor, weight in graph[current_node].items():
                new_cost = weight + current_cost
                if neighbor not in dist or new_cost < dist[neighbor]:
                    dist[neighbor] = new_cost
                    parent[neighbor] = current_node
                    heapq.heappush(queue, (new_cost, neighbor))
    return None
