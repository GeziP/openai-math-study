#!/usr/bin/env python3
"""校验学习关系数据。

用法：
    py tools/learning_graph.py data/learning-graph.json

关系方向：
    prereq  A -> B 表示先读 A 再读 B；
    next    A -> B 表示读完 A 接着读 B；
    related A -> B 只表示两侧互有关联，展示时不区分方向。
"""
import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
TYPES = ("prereq", "next", "related")
NODE_RE = re.compile(r"[0-9]{3}")


class LearningGraphError(ValueError):
    """关系数据含一个或多个可读错误。"""

    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("\n".join(self.errors))


def cyclic_nodes(nodes, edges):
    """返回有向图中参与循环的节点；边从先学/先读指向后学/后读。"""
    indegree = {node: 0 for node in nodes}
    outgoing = {node: [] for node in nodes}
    for source, target in edges:
        outgoing[source].append(target)
        indegree[target] += 1
    ready = sorted(node for node, count in indegree.items() if count == 0)
    visited = 0
    while ready:
        node = ready.pop()
        visited += 1
        for target in outgoing[node]:
            indegree[target] -= 1
            if indegree[target] == 0:
                ready.append(target)
                ready.sort()
    if visited == len(nodes):
        return set()
    return {node for node, count in indegree.items() if count > 0}


def problem_ids(root=ROOT):
    """返回当前构建实际有问题页的编号：上游家族与 src 指导的交集。"""
    family_path = os.path.join(root, "data", "families.json")
    with open(family_path, encoding="utf-8") as f:
        families = {x["id"] for x in json.load(f)["families"]}
    guided = set()
    for path in glob.glob(os.path.join(root, "src", "*.txt")):
        with open(path, encoding="utf-8") as f:
            guided.update(re.findall(r"(?m)^## ([0-9]{3})\s*$", f.read()))
    return families & guided


def validate_graph(data, valid_ids=None):
    """校验并原样返回数据；valid_ids 给定额外检查编号是否真有页面。"""
    errors = []
    if not isinstance(data, dict):
        raise LearningGraphError(["顶层必须是 JSON 对象"])
    if data.get("version") != 1:
        errors.append("version 必须是 1")

    nodes = data.get("nodes")
    relations = data.get("relations")
    if not isinstance(nodes, list):
        errors.append("nodes 必须是数组")
        nodes = []
    if not isinstance(relations, list):
        errors.append("relations 必须是数组")
        relations = []

    node_set = set()
    for i, node in enumerate(nodes):
        where = "nodes[%d]" % i
        if not isinstance(node, str) or not NODE_RE.fullmatch(node):
            errors.append("%s 必须是三位问题编号字符串，得到 %r" % (where, node))
            continue
        if node in node_set:
            errors.append("重复节点 %s" % node)
        node_set.add(node)
        if valid_ids is not None and node not in valid_ids:
            errors.append("未知问题编号 %s（没有对应问题页）" % node)

    degree = {node: 0 for node in node_set}
    seen = set()
    prereq_edges = []
    next_edges = []
    prereq_pairs = set()
    for i, rel in enumerate(relations):
        where = "relations[%d]" % i
        if not isinstance(rel, dict):
            errors.append("%s 必须是对象" % where)
            continue
        source, target, kind = rel.get("from"), rel.get("to"), rel.get("type")
        reason = rel.get("reason")
        for field, value in (("from", source), ("to", target)):
            if not isinstance(value, str) or not NODE_RE.fullmatch(value):
                errors.append("%s.%s 必须是三位问题编号，得到 %r" % (where, field, value))
        if kind not in TYPES:
            errors.append("%s.type 必须是 prereq、next 或 related，得到 %r" % (where, kind))
        if not isinstance(reason, str) or not reason.strip():
            errors.append("%s.reason 必须是非空学习理由" % where)

        if not all(isinstance(x, str) and NODE_RE.fullmatch(x) for x in (source, target)):
            continue
        if source not in node_set:
            errors.append("%s 引用未知节点 %s" % (where, source))
        if target not in node_set:
            errors.append("%s 引用未知节点 %s" % (where, target))
        if source not in node_set or target not in node_set:
            continue
        if source == target:
            errors.append("%s 是自引用：%s" % (where, source))
            continue

        degree[source] += 1
        degree[target] += 1
        if kind == "related":
            key = ("related",) + tuple(sorted((source, target)))
        else:
            key = (kind, source, target)
        if key in seen:
            errors.append("%s 重复关系：%s -> %s（%s）" % (where, source, target, kind))
        seen.add(key)

        if kind == "prereq":
            prereq_edges.append((source, target))
            prereq_pairs.add((source, target))
        elif kind == "next":
            next_edges.append((where, source, target))

    for where, source, target in next_edges:
        if (target, source) in prereq_pairs:
            errors.append("%s 的 next 方向与反向 prereq 冲突：%s -> %s" % (where, source, target))

    for node in sorted(node_set):
        if degree[node] == 0:
            errors.append("孤立节点 %s（没有任何关系）" % node)
        elif degree[node] > 3:
            errors.append("节点 %s 有 %d 条关系，超过每个节点最多 3 条的限制" % (node, degree[node]))

    prereq_cycle = cyclic_nodes(node_set, prereq_edges)
    if prereq_cycle:
        errors.append("prereq 关系形成循环，循环检查未通过，受影响节点：%s" % ", ".join(sorted(prereq_cycle)))

    order_edges = prereq_edges + [(source, target) for _where, source, target in next_edges]
    order_cycle = cyclic_nodes(node_set, order_edges) - prereq_cycle
    if order_cycle:
        errors.append("prereq/next 学习顺序形成循环，受影响节点：%s" % ", ".join(sorted(order_cycle)))

    if errors:
        raise LearningGraphError(errors)
    return data


def load_graph(path, valid_ids=None):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except OSError as exc:
        raise LearningGraphError(["无法读取 %s：%s" % (path, exc)]) from exc
    except json.JSONDecodeError as exc:
        raise LearningGraphError(["%s 不是合法 JSON：第 %d 行第 %d 列：%s" %
                                  (path, exc.lineno, exc.colno, exc.msg)]) from exc
    return validate_graph(data, valid_ids)


def relations_for(data, node_id):
    """按页面展示方向分组；related 同时接收入边与出边。"""
    groups = {kind: [] for kind in TYPES}
    for rel in data["relations"]:
        kind = rel["type"]
        if kind == "prereq" and rel["to"] == node_id:
            groups[kind].append(dict(rel, other=rel["from"]))
        elif kind == "next" and rel["from"] == node_id:
            groups[kind].append(dict(rel, other=rel["to"]))
        elif kind == "related" and node_id in (rel["from"], rel["to"]):
            other = rel["to"] if rel["from"] == node_id else rel["from"]
            groups[kind].append(dict(rel, other=other))
    return groups


def main(argv=None):
    parser = argparse.ArgumentParser(description="校验数学学习关系数据")
    parser.add_argument("path", help="learning-graph.json 路径")
    args = parser.parse_args(argv)
    try:
        data = load_graph(args.path, problem_ids())
    except LearningGraphError as exc:
        print("学习关系校验失败：", file=sys.stderr)
        for error in exc.errors:
            print("  - " + error, file=sys.stderr)
        return 1
    counts = {kind: sum(rel["type"] == kind for rel in data["relations"]) for kind in TYPES}
    print("学习关系校验通过：%d 个节点，%d 条关系（prereq %d / next %d / related %d）。" % (
        len(data["nodes"]), len(data["relations"]), counts["prereq"], counts["next"], counts["related"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
