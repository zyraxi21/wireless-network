// 练习 16：用优先队列按时延从小到大处理候选记录。

#include <functional>
#include <iostream>
#include <queue>
#include <string>
#include <unordered_set>
#include <utility>
#include <vector>

using namespace std;

// 将候选记录按时延从小到大依次取出，返回对应的节点名列表。
//
// entries 中每项为 {时延, 节点名}，例如 {10, "B"}。
//
// 要求：
// 1. 按时延从小到大返回所有记录对应的节点名（不去重）；
// 2. 时延相同时，按节点名字典序从小到大排列；
// 3. 输入为空时，返回空 vector。
vector<string> pop_in_order(const vector<pair<int, string>> &entries)
{
    vector<string> result;
    using State = pair<int, string>;
    priority_queue<State, vector<State>, greater<State>> pq;
    for (const auto& entry : entries)
    {
        pq.push(entry);
    }
    while (!pq.empty())
    {
        State current = pq.top();
        pq.pop();
        result.push_back(current.second);
    }

    return result;
}

// 将候选记录按时延从小到大取出，但每个节点只保留第一次出现的结果。
//
// entries 中可能包含同一个节点的多次记录，例如 {20, "D"} 和 {3, "D"}。
//
// 要求：
// 1. 按时延从小到大依次处理候选记录；
// 2. 若某节点已经出现在结果中，忽略后续再次出现的该节点；
// 3. 输入为空时，返回空 vector。
vector<string> pop_unique_in_order(const vector<pair<int, string>> &entries)
{
    vector<string> result;
    using State = pair<int, string>;
    priority_queue<State, vector<State>, greater<State>> pq;
    unordered_set<string> checked;
    for (const auto& entry : entries)
    {
        pq.push(entry);
    }
    while (!pq.empty())
    {
        State current = pq.top();
        pq.pop();
        if (checked.contains(current.second))
        {
            continue;
        }
        result.push_back(current.second);
        checked.insert(current.second);
    }

    return result;
}

void print_vec(const vector<string> &items)
{
    cout << "[";
    for (size_t i = 0; i < items.size(); ++i)
    {
        if (i > 0)
            cout << ", ";
        cout << items[i];
    }
    cout << "]\n";
}

int main()
{
    vector<pair<int, string>> entries = {
        {20, "D"},
        {10, "B"},
        {1, "C"},
        {3, "D"},
        {3, "E"},
    };

    // 任务 1：不去重，按时延从小到大全部取出
    print_vec(pop_in_order(entries)); // 期望 [C, D, E, B, D]
    print_vec(pop_in_order({}));      // 期望 []

    // 任务 2：去重，每个节点只保留时延最小的第一次
    print_vec(pop_unique_in_order(entries));                        // 期望 [C, D, E, B]
    print_vec(pop_unique_in_order({{5, "A"}, {2, "A"}, {9, "A"}})); // 期望 [A]
    print_vec(pop_unique_in_order({}));                             // 期望 []

    return 0;
}
