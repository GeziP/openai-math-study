# -*- coding: utf-8 -*-
"""同步/解析的单元测试（只用标准库）：  python -m unittest discover -s tools -p "test_*.py" -v

2026-12 上游第一次把 Lean 说明（lean/docs/385.md）列进了 overview.tex 的"论文"栏。旧代码把它当论文：
页面写"5 篇论文"、总数比上游 README 多 1，而所有检查都是绿的。这里把这类"数字悄悄不对"的情形钉死。
"""
import os
import sys
import tempfile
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


def fam(i, subject_id=1, title="t", desc="d", papers=None, lean=False):
    if papers is None:
        papers = [{"title": "p" + i, "path": "preprints/%s/p.pdf" % i}]
    return {"id": i, "title": title, "desc": desc, "subject_id": subject_id, "subject": "S%d" % subject_id,
            "papers": papers, "lean": lean}


def report(old, new, files):
    meta = {"commit": "a" * 40, "commit_date": "2026-12-14T00:00:00+00:00", "papers": len(new), "lean_families": 0}
    old_meta = {"commit": "b" * 40, "commit_date": "2026-12-01T00:00:00+00:00"}
    with tempfile.TemporaryDirectory() as d:   # 空目录：没有 history.md
        return sync_upstream.make_report({"families": old}, old_meta, {"families": new}, meta, d, files)


class AffectedGuides(unittest.TestCase):
    """同步报告末尾要按导览文件列出"哪些导览要人工处理"，维护者不必再去 grep 家族编号在哪个文件。"""
    FILES = {"001": "src/01-a.txt", "002": "src/01-b.txt", "003": "src/02-a.txt"}

    def test_lists_new_changed_and_removed_guides_by_file(self):
        old = [fam("001"), fam("002"), fam("003", subject_id=2)]
        new = [fam("001", desc="changed"), fam("002"), fam("004")]
        text, _ = report(old, new, self.FILES)
        self.assertIn("## 需要人工处理的导览（按文件）", text)
        self.assertIn("- `src/01-a.txt`：`001`：摘要有变化，要重新核对", text)
        # 新增的 004 属于学科 1：建议放进该学科里编号最大的 002 所在的文件
        self.assertIn("- `src/01-b.txt`：新增 `004`，要新写导览", text)
        self.assertIn("- `src/02-a.txt`：`003`：上游已经删除", text)

    def test_several_reasons_for_one_family_are_merged(self):
        old = [fam("001", title="a")]
        new = [fam("001", title="b", desc="x", papers=[], lean=True)]
        text, _ = report(old, new, self.FILES)
        self.assertIn("`001`：标题、摘要、论文、Lean 说明有变化，要重新核对", text)

    def test_new_families_of_one_file_share_a_line(self):
        text, _ = report([fam("001")], [fam("001"), fam("004"), fam("005")], self.FILES)
        self.assertIn("- `src/01-a.txt`：新增 `004` `005`，要新写导览", text)

    def test_new_subject_has_no_file_yet(self):
        text, _ = report([fam("001")], [fam("001"), fam("002", subject_id=9)], self.FILES)
        self.assertIn("- （新学科 S9 还没有导览文件，需要新建）：新增 `002`，要新写导览", text)

    def test_no_section_when_nothing_changed(self):
        text, changes = report([fam("001")], [fam("001")], self.FILES)
        self.assertEqual(changes, 0)
        self.assertNotIn("需要人工处理的导览", text)


class GuideFiles(unittest.TestCase):
    def test_scans_family_headers_only(self):
        files = {"01-a.txt": "## 001\nzh: x\n\n## 002\nzh: y\n", "00-glossary.txt": "## prime\nname: x\n",
                 "18-primers.txt": "## subject:1\n", "notes.md": "## 003\n"}
        with tempfile.TemporaryDirectory() as d:
            for name, body in files.items():
                with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as f:
                    f.write(body)
            self.assertEqual(sync_upstream.guide_files(d), {"001": "src/01-a.txt", "002": "src/01-a.txt"})

    def test_real_src_directory_is_found(self):
        # 防止块头格式改了以后这里悄悄变成空表：仓库自己的 src/ 里一定能扫出一批导览
        found = sync_upstream.guide_files()
        self.assertGreater(len(found), 100)
        self.assertTrue(all(os.path.exists(os.path.join(sync_upstream.REPO_DIR, p)) for p in found.values()))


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
