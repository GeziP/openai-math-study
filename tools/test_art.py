import math
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import art  # noqa: E402


def noisy(fn):
    """让大约 2/3 的调用在最后一位上差 1（上一个或下一个浮点数），模拟不同平台的数学库对 sin/cos 的取舍差异。"""
    def g(x):
        y = fn(x)
        k = int(abs(x) * 1e9) % 3
        if k == 0:
            return math.nextafter(y, math.inf)
        if k == 1:
            return math.nextafter(y, -math.inf)
        return y
    return g


class Deterministic(unittest.TestCase):
    """配图文档里写着"输出是确定的"：同一份代码在 Windows 与 Linux 上必须画出同一张图。

    曾经的问题：mesh（环面网格）按深度排序，镜像对称的方块深度在数学上相等，
    谁先谁后全看浮点数最后一位的噪声，于是线上（Linux）和本地（Windows）的 SVG 里方块顺序不一样。"""

    def test_every_viz_is_stable_under_libm_noise(self):
        for name in sorted(art._VIZ):
            with self.subTest(viz=name):
                base = art.render(name, 204)
                with mock.patch.object(math, "sin", noisy(math.sin)), mock.patch.object(math, "cos", noisy(math.cos)):
                    perturbed = art.render(name, 204)
                self.assertTrue(base == perturbed, "%s 的输出会随浮点噪声改变" % name)

    def test_render_is_repeatable(self):
        for name in sorted(art._VIZ):
            self.assertEqual(art.render(name, 77), art.render(name, 77), name)


if __name__ == "__main__":
    unittest.main()
