# -*- coding: utf-8 -*-
import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import learning_graph  # noqa: E402
import build  # noqa: E402


def graph():
    return {
        "version": 1,
        "nodes": ["001", "002", "003"],
        "relations": [
            {"from": "001", "to": "002", "type": "prereq", "reason": "先掌握基础工具，再进入后续问题。"},
            {"from": "002", "to": "003", "type": "next", "reason": "读完当前问题后自然进入下一个问题。"},
            {"from": "001", "to": "003", "type": "related", "reason": "两者使用相似的工具但研究不同对象。"},
        ],
    }


class Validation(unittest.TestCase):
    def assertErrors(self, data, text, valid_ids=None):
        with self.assertRaises(learning_graph.LearningGraphError) as caught:
            learning_graph.validate_graph(data, valid_ids)
        message = "\n".join(caught.exception.errors)
        self.assertIn(text, message)
        return message

    def test_valid_graph(self):
        data = graph()
        self.assertIs(learning_graph.validate_graph(data), data)

    def test_unknown_reference(self):
        data = graph()
        data["relations"][0]["to"] = "999"
        self.assertErrors(data, "引用未知节点 999")

    def test_unknown_page_id(self):
        self.assertErrors(graph(), "未知问题编号 003", {"001", "002"})

    def test_duplicate_node(self):
        data = graph()
        data["nodes"].append("001")
        self.assertErrors(data, "重复节点 001")

    def test_duplicate_relation(self):
        data = graph()
        data["relations"].append(copy.deepcopy(data["relations"][0]))
        self.assertErrors(data, "重复关系")

    def test_reverse_related_is_duplicate(self):
        data = graph()
        data["relations"][2]["from"], data["relations"][2]["to"] = "003", "001"
        data["relations"].append({"from": "001", "to": "003", "type": "related", "reason": "同一个关联写第二次。"})
        self.assertErrors(data, "重复关系")

    def test_self_reference(self):
        data = graph()
        data["relations"][0]["to"] = "001"
        self.assertErrors(data, "自引用")

    def test_prereq_cycle(self):
        data = graph()
        data["relations"] = [
            {"from": "001", "to": "002", "type": "prereq", "reason": "先学一。"},
            {"from": "002", "to": "003", "type": "prereq", "reason": "先学二。"},
            {"from": "003", "to": "001", "type": "prereq", "reason": "先学三。"},
        ]
        self.assertErrors(data, "prereq 关系形成循环")

    def test_isolated_node(self):
        data = graph()
        data["nodes"].append("004")
        self.assertErrors(data, "孤立节点 004")

    def test_too_many_relations(self):
        data = graph()
        data["nodes"].extend(["004", "005"])
        data["relations"].append({"from": "001", "to": "004", "type": "related", "reason": "额外关联。"})
        data["relations"].append({"from": "001", "to": "005", "type": "related", "reason": "另一个额外关联。"})
        self.assertErrors(data, "超过每个节点最多 3 条")

    def test_bad_type_and_empty_reason(self):
        data = graph()
        data["relations"][0]["type"] = "optional"
        data["relations"][0]["reason"] = "  "
        message = self.assertErrors(data, "type 必须是")
        self.assertIn("reason 必须是非空学习理由", message)

    def test_same_direction_next_and_prereq_are_consistent(self):
        data = graph()
        data["relations"].insert(0, {"from": "001", "to": "002", "type": "next", "reason": "同向进阶。"})
        self.assertIs(learning_graph.validate_graph(data), data)

    def test_reverse_next_and_prereq_conflict(self):
        data = graph()
        data["relations"].insert(0, {"from": "002", "to": "001", "type": "next", "reason": "反向进阶。"})
        self.assertErrors(data, "next 方向与反向 prereq 冲突")

    def test_next_cycle(self):
        data = graph()
        data["relations"] = [
            {"from": "001", "to": "002", "type": "next", "reason": "先读一。"},
            {"from": "002", "to": "003", "type": "next", "reason": "再读二。"},
            {"from": "003", "to": "001", "type": "next", "reason": "最后回到一。"},
        ]
        self.assertErrors(data, "prereq/next 学习顺序形成循环")

    def test_mixed_prereq_next_cycle(self):
        data = graph()
        data["relations"] = [
            {"from": "001", "to": "002", "type": "prereq", "reason": "先学一。"},
            {"from": "002", "to": "003", "type": "next", "reason": "再读二。"},
            {"from": "003", "to": "001", "type": "prereq", "reason": "先备三。"},
        ]
        self.assertErrors(data, "prereq/next 学习顺序形成循环")

    def test_relation_display_direction(self):
        groups = learning_graph.relations_for(graph(), "002")
        self.assertEqual([x["other"] for x in groups["prereq"]], ["001"])
        self.assertEqual([x["other"] for x in groups["next"]], ["003"])
        self.assertEqual(groups["related"], [])
        groups = learning_graph.relations_for(graph(), "001")
        self.assertEqual([x["other"] for x in groups["related"]], ["003"])

    def test_repository_data(self):
        path = os.path.join(learning_graph.ROOT, "data", "learning-graph.json")
        data = learning_graph.load_graph(path, learning_graph.problem_ids())
        self.assertGreaterEqual(len(data["nodes"]), 30)
        self.assertTrue(all(1 <= sum(node in (r["from"], r["to"]) for r in data["relations"]) <= 3
                            for node in data["nodes"]))


class Rendering(unittest.TestCase):
    def test_static_sections_use_display_direction_and_relative_links(self):
        data = {
            "version": 1,
            "nodes": ["001", "002", "003", "004"],
            "relations": [
                {"from": "001", "to": "002", "type": "prereq", "reason": "先备理由"},
                {"from": "002", "to": "003", "type": "next", "reason": "进阶理由"},
                {"from": "004", "to": "002", "type": "related", "reason": "相关理由"},
            ],
        }
        guides = {node: {"f": {"zh": "问题 " + node}} for node in data["nodes"]}
        html = build.learning_graph_sections("002", data, guides)
        for label in ("读之前先看", "接下来读", "为什么相关"):
            self.assertIn(label, html)
        self.assertIn('href="001.html" data-learning-id="001"', html)
        self.assertIn('href="003.html" data-learning-id="003"', html)
        self.assertIn('href="004.html" data-learning-id="004"', html)
        self.assertIn("先备理由", html)
        self.assertIn("进阶理由", html)
        self.assertIn("相关理由", html)


class CommandLine(unittest.TestCase):
    def run_cli(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "graph.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            env = dict(os.environ, PYTHONIOENCODING="utf-8")
            return subprocess.run([sys.executable, os.path.join(HERE, "learning_graph.py"), path],
                                  capture_output=True, text=True, encoding="utf-8", env=env)

    def test_invalid_data_exits_nonzero_with_readable_error(self):
        data = graph()
        data["relations"][0]["to"] = "999"
        result = self.run_cli(data)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("学习关系校验失败", result.stderr)
        self.assertIn("未知节点 999", result.stderr)


if __name__ == "__main__":
    unittest.main()
