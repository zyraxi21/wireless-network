// 练习 17：用 Dijkstra 计算起点到所有可达节点的最短时延。

#include <bits/stdc++.h>

using namespace std;

// 带权邻接表：graph[u] 是节点 u 的所有邻边 {邻居节点名, 边时延}
using Graph = unordered_map<string, vector<pair<string, int>>>;

// 计算从 start 出发到图中所有可达节点的最小总时延。
//
// 要求：
// 1. 返回一个 map，记录起点 start 到每个可达节点的最小总时延（起点到自身为 0）；
// 2. 从 start 无法到达的节点，不要出现在返回结果中；
// 3. 若 start 不在 graph 中，返回空 map；
// 4. 所有边权均为非负整数。
unordered_map<string, int> dijkstra_dist(const Graph &graph, const string &start)
{
    // unordered_map：哈希表
    unordered_map<string, int> dist;

    if (!graph.contains(start))
    {
        return dist;
    }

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

        // 判定当前节点的所有邻居节点
        for (const auto &[neighbor, weight] : graph.at(current_node))
        {
            int new_cost = weight + current_cost; // new_cost 是从起始节点到当前节点的邻居节点的总时延
            // 入队条件：该邻居节点没有记录过或者新的时延严格小于原来记录的时延
            if (!dist.contains(neighbor) || new_cost < dist.at(neighbor))
            {
                dist[neighbor] = new_cost;     // dist 只是当前遍历过程中的最短时延路径
                pq.push({new_cost, neighbor}); // 将新记录送进列表
            }
        }
    }
    return dist;

    // 写法 A
    // // unordered_map：哈希表
    // unordered_map<string, int> dist;

    // if (!graph.contains(start))
    // {
    //     return dist;
    // }

    // using State = pair<int, string>;
    // priority_queue<State, vector<State>, greater<State>> pq;

    // pq.push({0, start});
    // while (!pq.empty())
    // {
    //     State current = pq.top();
    //     pq.pop();
    //     if (dist.contains(current.second))
    //     {
    //         continue;
    //     }
    //     dist[current.second] = current.first; // 一旦写入，就一定是最终的最短时延路径
    //     for (const auto &node : graph.at(current.second))
    //     {
    //         pq.push({node.second + dist.at(current.second), node.first});
    //     }
    // }
    // return dist;
}

void print_dist(const unordered_map<string, int> &dist)
{
    map<string, int> ordered(dist.begin(), dist.end());
    cout << "{";
    bool first = true;
    for (const auto &[node, cost] : ordered)
    {
        if (!first)
            cout << ", ";
        cout << node << ": " << cost;
        first = false;
    }
    cout << "}\n";
}

int main()
{
    // 图 1：练习 15 的图 + 一个孤立不可达节点 F
    Graph graph = {
        {"A", {{"B", 10}, {"C", 1}}},
        {"B", {{"A", 10}, {"D", 10}}},
        {"C", {{"A", 1}, {"E", 1}}},
        {"D", {{"B", 10}, {"E", 1}}},
        {"E", {{"C", 1}, {"D", 1}}},
        {"F", {}},
    };

    print_dist(dijkstra_dist(graph, "A")); // 期望 {A: 0, B: 10, C: 1, D: 3, E: 2}
    print_dist(dijkstra_dist(graph, "F")); // 期望 {F: 0}
    print_dist(dijkstra_dist(graph, "Z")); // 期望 {}

    // 图 2：会触发二次松弛与跳过过期记录（D 先被算成 12，后被更新成 4）
    Graph relax_graph = {
        {"A", {{"B", 2}, {"C", 3}}},
        {"B", {{"A", 2}, {"D", 10}}},
        {"C", {{"A", 3}, {"D", 1}}},
        {"D", {{"B", 10}, {"C", 1}}},
    };

    print_dist(dijkstra_dist(relax_graph, "A")); // 期望 {A: 0, B: 2, C: 3, D: 4}

    // 图 3：直连边比绕路更慢（A->B 直连 10，但 A->C->B 只要 3）
    Graph detour_graph = {
        {"A", {{"B", 10}, {"C", 1}}},
        {"B", {{"A", 10}, {"C", 2}}},
        {"C", {{"A", 1}, {"B", 2}}},
    };

    print_dist(dijkstra_dist(detour_graph, "A")); // 期望 {A: 0, B: 3, C: 1}

    // 图 3：直连边比绕路更慢（A->B 直连 10，但 A->C->B 只要 3）
    Graph graph_with_0_weight = {
        {"A", {{"B", 10}, {"C", 1}}},
        {"B", {{"A", 10}, {"D", 10}}},
        {"C", {{"A", 1}, {"E", 0}}},
        {"D", {{"B", 10}, {"E", 1}}},
        {"E", {{"C", 0}, {"D", 1}}},
        {"F", {}},
    };

    print_dist(dijkstra_dist(graph_with_0_weight, "A")); // 期望 {我也不知道}

    return 0;
}
