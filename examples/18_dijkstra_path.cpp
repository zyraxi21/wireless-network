// 练习 18：完整 Dijkstra 选路——返回从 start 到 end 的最短路径与总时延。

#include <bits/stdc++.h>

using namespace std;

// 带权邻接表：graph[u] 是节点 u 的所有邻边 {邻居节点名, 边时延}
using Graph = unordered_map<string, vector<pair<string, int>>>;

struct RouteResult
{
    bool found;          // true 表示可达，false 表示不可达
    int total_cost;      // 最小总时延（不可达时为 -1）
    vector<string> path; // 最优路径（不可达时为空）
};

// 使用 Dijkstra 查找从 start 到 end 的总时延最小路径。
//
// 要求：
// 1. 可达时返回 {true, 最小总时延, 完整路径}，路径从 start 开始、到 end 结束；
// 2. start 或 end 不在 graph 中，或 start 无法到达 end 时，返回 {false, -1, {}}；
// 3. start == end 且节点在 graph 中时，返回 {true, 0, {start}}；
// 4. 所有边权均为非负整数。
RouteResult dijkstra_shortest_path(const Graph &graph, const string &start, const string &end)
{
    if (!graph.contains(start) || !graph.contains(end))
    {
        return {false, -1, {}};
    }
    unordered_map<string, int> dist;
    unordered_map<string, string> parent;
    vector<string> path;

    using State = pair<int, string>;
    priority_queue<State, vector<State>, greater<State>> pq;

    dist[start] = 0;
    pq.push({0, start});
    while (!pq.empty())
    {
        // 取出队列头节点
        auto [current_cost, current_node] = pq.top();
        pq.pop();

        if (dist.at(current_node) < current_cost)
        {
            continue;
        }

        if (current_node == end)
        {
            while (parent.contains(current_node))
            {
                path.push_back(current_node);
                current_node = parent[current_node];
            }
            path.push_back(start);
            reverse(path.begin(), path.end());
            return {true, current_cost, path};
        }

        if (auto it = graph.find(current_node); it != graph.end())
        {
            // 判定当前节点的所有邻居节点
            for (const auto &[neighbor, weight] : it->second)
            {
                int new_cost = weight + current_cost; // new_cost 是从起始节点到当前节点的邻居节点的总时延
                // 入队条件：该邻居节点没有记录过或者新的时延严格小于原来记录的时延
                if (!dist.contains(neighbor) || new_cost < dist.at(neighbor))
                {
                    dist[neighbor] = new_cost; // dist 只是当前遍历过程中的最短时延路径
                    parent[neighbor] = current_node;
                    pq.push({new_cost, neighbor}); // 将新记录送进列表
                }
            }
        }
    }
    return {false, -1, {}};
}

void print_result(const RouteResult &res)
{
    cout << (res.found ? "found" : "not found")
         << ", cost=" << res.total_cost << ", path=[";
    for (size_t i = 0; i < res.path.size(); ++i)
    {
        if (i > 0)
            cout << " -> ";
        cout << res.path[i];
    }
    cout << "]\n";
}

int main()
{
    // 图 1：练习 15 的图（BFS 会选 A->B->D 共 2 跳但时延 20；Dijkstra 应选时延 3 的路）
    Graph graph = {
        {"A", {{"B", 10}, {"C", 1}}},
        {"B", {{"A", 10}, {"D", 10}}},
        {"C", {{"A", 1}, {"E", 1}}},
        {"D", {{"B", 10}, {"E", 1}}},
        {"E", {{"C", 1}, {"D", 1}}},
        {"F", {}},
    };

    print_result(dijkstra_shortest_path(graph, "A", "D")); // 期望 found, cost=3, path=[A -> C -> E -> D]
    print_result(dijkstra_shortest_path(graph, "A", "F")); // 期望 not found, cost=-1, path=[]
    print_result(dijkstra_shortest_path(graph, "A", "A")); // 期望 found, cost=0, path=[A]
    print_result(dijkstra_shortest_path(graph, "F", "F")); // 期望 found, cost=0, path=[F]
    print_result(dijkstra_shortest_path(graph, "A", "Z")); // 期望 not found, cost=-1, path=[]
    print_result(dijkstra_shortest_path(graph, "Z", "Z")); // 期望 not found, cost=-1, path=[]

    // 图 2：会触发 parent 覆盖（D 最初来自 B 时延 12，后来改由 C 到达时延 4）
    Graph relax_graph = {
        {"A", {{"B", 2}, {"C", 3}}},
        {"B", {{"A", 2}, {"D", 10}}},
        {"C", {{"A", 3}, {"D", 1}}},
        {"D", {{"B", 10}, {"C", 1}}},
    };

    print_result(dijkstra_shortest_path(relax_graph, "A", "D")); // 期望 found, cost=4, path=[A -> C -> D]

    // 图 3：直连边比绕路慢（A->B 直连 10，A->C->B 只要 3）
    Graph detour_graph = {
        {"A", {{"B", 10}, {"C", 1}}},
        {"B", {{"A", 10}, {"C", 2}}},
        {"C", {{"A", 1}, {"B", 2}}},
    };

    print_result(dijkstra_shortest_path(detour_graph, "A", "B")); // 期望 found, cost=3, path=[A -> C -> B]

    // 图 4：含 0 权边（C—E 时延 0）
    Graph zero_graph = {
        {"A", {{"B", 10}, {"C", 1}}},
        {"B", {{"A", 10}, {"D", 10}}},
        {"C", {{"A", 1}, {"E", 0}}},
        {"D", {{"B", 10}, {"E", 1}}},
        {"E", {{"C", 0}, {"D", 1}}},
    };

    print_result(dijkstra_shortest_path(zero_graph, "A", "D")); // 期望 found, cost=2, path=[A -> C -> E -> D]

    return 0;
}
