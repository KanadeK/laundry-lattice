# Laundry Lattice

**把真实的一堆衣物，精确分成最少的洗衣机兼容批次，并说明每个选择为什么成立。**

[English](README.md)

Laundry Lattice 是一个本地优先的命令行规划器。你明确填写衣物护理边界和自家洗衣机实际具备的程序；工具会求出最少批次数的精确最优解，为每一批选择兼容程序，并输出温度、机械作用、脱水转速、卫生分组、颜色和容量的交集证据。

它不是衣橱界面、护理符号 OCR、洗涤剂建议器或“AI 猜测安全”的应用。运行时零第三方依赖，不联网，也不会替用户补猜缺失护理信息。

## 快速体验

需要 Python 3.11 或更高版本。

```console
git clone --branch v0.1.0 --depth 1 https://github.com/KanadeK/laundry-lattice.git
cd laundry-lattice
python -m pip install .
laundry-lattice plan examples/weekend.json
```

从源码仓库运行：

```console
uv sync --locked
uv run laundry-lattice plan examples/weekend.json
```

有效但无法规划的输入返回 `1`，并列出真实阻塞原因：

```console
laundry-lattice plan examples/blocked.json
```

格式或字段无效的输入返回 `2`：

```console
laundry-lattice validate examples/invalid.json
```

## 精确目标

在最多 20 件衣物的公开限制内，依次最小化：

1. 洗涤批次数；
2. 用户声明的程序总成本；
3. 程序总时长；
4. 稳定的字典序决胜。

“精确”只针对输入中明确声明的数学模型，不代表绝对不会损伤衣物。Laundry Lattice 不识别护理标签，也不提供洗涤剂、去渍、烘干、干洗或医疗卫生建议。

## 命令

```text
laundry-lattice plan INPUT [--format terminal|json|markdown] [--output PATH]
laundry-lattice validate INPUT
laundry-lattice --version
```

完整输入示例见 [examples/weekend.json](examples/weekend.json)，架构与边界见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)，失败修复路线见 [docs/FAILURE_GUIDE.md](docs/FAILURE_GUIDE.md)。

## 开发验收

```console
uv sync --locked
uv run python scripts/check.py
```

该命令会执行格式、静态检查、严格类型检查、90% 分支覆盖门禁、依赖审计、三种示例结果、构建、校验和以及隔离安装后的真实 CLI 冒烟测试。

MIT 许可证，见 [LICENSE](LICENSE)。
