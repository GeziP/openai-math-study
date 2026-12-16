# -*- coding: utf-8 -*-
"""同步/解析的单元测试（只用标准库）：  python -m unittest discover -s tools -p "test_*.py" -v

2026-12 上游第一次把 Lean 说明（lean/docs/385.md）列进了 overview.tex 的"论文"栏。旧代码把它当论文：
页面写"5 篇论文"、总数比上游 README 多 1，而所有检查都是绿的。这里把这类"数字悄悄不对"的情形钉死。
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parse_overview  # noqa: E402
import sync_upstream  # noqa: E402

BLOB = "https://github.com/openai/math/blob/main/"
TEX = r"""
\documentclass{article}
\newcommand{\resultentry}[4]{}
\begin{document}
\cataloguesection{Number theory}{1}
\resultentry{384}{Extended Riemann hypothesis}{Proves it.}{\href{%(b)spreprints/Erh-December-11-2026/paper.pdf}{Extended RH}}
\resultentry{385}{Beal's conjecture}{Proves $x^i+y^j=z^k$.}{%%
\href{%(b)spreprints/Beal-December-14-2026/paper.pdf}{Beal}
\href{%(b)spreprints/Odd%%20name-December-14-2026/paper.pdf}{Second}
\href{%(b)slean/docs/385.md}{Lean proofs of Beal and Fermat}}
\end{document}
""" % {"b": BLOB}

README = "The current catalogue contains 3 manuscripts organized into 2 families. A family groups related papers."


def parsed():
    subjects, entries = parse_overview.parse(TEX)
    paths = {"preprints/Erh-December-11-2026/paper.pdf", "preprints/Beal-December-14-2026/paper.pdf",
             "preprints/Odd name-December-14-2026/paper.pdf", "lean/docs/385.md"}
    sync_upstream.annotate(entries, paths)
    return entries


class ParseLeanDocs(unittest.TestCase):
    def test_lean_doc_is_not_a_paper(self):
        e = {x["id"]: x for x in parsed()}
        self.assertEqual([p["title"] for p in e["385"]["papers"]], ["Beal", "Second"])
        self.assertEqual([d["path"] for d in e["385"]["lean_docs"]], ["lean/docs/385.md"])
        self.assertEqual(e["384"]["lean_docs"], [])

    def test_percent_escapes_in_paths_are_decoded(self):
        e = {x["id"]: x for x in parsed()}
        self.assertEqual(e["385"]["papers"][1]["path"], "preprints/Odd name-December-14-2026/paper.pdf")

    def test_lean_flag_and_exists(self):
        e = {x["id"]: x for x in parsed()}
        self.assertTrue(e["385"]["lean"])
        self.assertFalse(e["384"]["lean"])
        self.assertTrue(all(p["exists"] for x in e.values() for p in x["papers"] + x["lean_docs"]))


class Problems(unittest.TestCase):
    def test_consistent_data_has_no_problems(self):
        self.assertEqual(sync_upstream.find_problems(parsed(), README), [])

    def test_total_must_match_upstream_readme(self):
        # 旧代码的情形：把 Lean 说明也算成论文 → 比 README 多 1
        p = sync_upstream.find_problems(parsed(), README.replace("3 manuscripts", "2 manuscripts"))
        self.assertEqual(len(p), 1)
        self.assertIn("README 写 2 篇/2 个家族，解析得到 3 篇/2 个家族", p[0])

    def test_family_count_must_match(self):
        p = sync_upstream.find_problems(parsed(), README.replace("2 families", "5 families"))
        self.assertEqual(len(p), 1)
        self.assertIn("5 个家族", p[0])

    def test_missing_readme_sentence_is_a_problem_not_a_silent_pass(self):
        p = sync_upstream.find_problems(parsed(), "no counts here")
        self.assertEqual(len(p), 1)
        self.assertIn("交叉核对", p[0])

    def test_unknown_entry_kind_is_flagged(self):
        entries = parsed()
        entries[0]["papers"][0]["path"] = "somewhere/else.pdf"
        p = sync_upstream.find_problems(entries, README)
        self.assertTrue(any("既不是 preprints/ 下的论文" in x for x in p))

    def test_non_github_link_is_flagged_once(self):
        entries = parsed()
        entries[0]["papers"][0].update(path=None, exists=False)
        p = sync_upstream.find_problems(entries, README)
        self.assertEqual(len([x for x in p if "既不是" in x]), 1)
        self.assertFalse(any("找不到对应文件" in x for x in p))

    def test_lean_doc_under_the_wrong_family(self):
        entries = parsed()
        entries[0]["lean_docs"].append({"title": "x", "url": "", "path": "lean/docs/385.md", "exists": True})
        p = sync_upstream.find_problems(entries, README)
        self.assertTrue(any("别的家族" in x for x in p))

    def test_missing_file_is_flagged(self):
        entries = parsed()
        entries[1]["papers"][0]["exists"] = False
        self.assertTrue(any("找不到对应文件" in x for x in sync_upstream.find_problems(entries, README)))


class ReadmeCounts(unittest.TestCase):
    def test_parses_the_real_sentence(self):
        s = "The current catalogue contains 752 manuscripts organized into 380 families. A family groups"
        self.assertEqual(sync_upstream.readme_counts(s), (752, 380))

    def test_tolerates_line_wrap_and_british_spelling(self):
        self.assertEqual(sync_upstream.readme_counts("contains 7\nmanuscripts organised into\n3 families"), (7, 3))

    def test_none_when_absent(self):
        self.assertIsNone(sync_upstream.readme_counts("nothing"))


if __name__ == "__main__":
    unittest.main()
