<div align="center">

<img src="assets/banner.zh-CN.svg" alt="PermitGridForge · 读取一次，重试配额归零" width="100%">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/PermitGridForge/actions/workflows/ci.yml)

</div>

**按调用者的授权逐次复盘工具调用，区分已耗尽的配额和从未授予的权限。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

读取项目只获准一次。重试时额度已耗尽，这次拒绝不再扣减额度。随后提出的写入请求则缺少对应授权。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python permitgridforge.py examples/quota.json --json
```

[输入](examples/quota.json) → [完整报告](examples/quota.report.json)，`REVIEW`，退出码 `1`。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

```json
{"calls":3,"denied":2,"unused_grants":0,"quota_denials":1}
```

</details>

<img src="assets/concept.zh-CN.svg" alt="首次读取用掉唯一的调用额度，重试时额度为零，写入则从未获得授权。" width="100%">

> 分开核对重试策略与写入请求。增加读取额度无法授予写入权限。

## 如何回放有限次授权

给授权项增加整数 `max_calls`（0 到 10⁹）。省略时，该参与者、工具、资源和操作的精确组合可不限次使用。调用按输入顺序检查，只有允许的调用消耗一次额度。设为 0 可停用该授权。

只要有一项设了上限，`details.calls` 就会列出原因和余额。重试时 `reason` 为 `quota_exhausted`，`remaining` 为 0。写入时原因为 `no_grant`，余额为 `null`。通过的请求原因为 `null`。每份计划独立计数，离线检查不触发调用，也不负责运行时鉴权。

## 为什么用 PermitGridForge

- 只读调用者发起写入。
- 授权对象与实际资源不同。
- 清单保留了未使用的能力。

## 工作原理

把授权按参与者、工具、资源和操作建立索引。逐项核对计划中的调用，分别列出缺少的精确权限和未使用的授权。空授权列表会拒绝全部调用，标识中的通配符不会展开。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python permitgridforge.py examples/clean.json
python -m pip install .
permitgridforge examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
permitgridforge examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="PermitGridForge 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

```python
import json
from pathlib import Path
from permitgridforge import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["calls"][0]["operation"] = "write"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

预期摘要

```json
{
  "calls": 1,
  "denied": 1,
  "unused_grants": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
permitgridforge examples/clean.json --json > report.json
```

## 输入与输出

`grants` 和 `calls` 的每项都需要四个非空字符串 `actor`、`tool`、`resource`、`operation`。调用另需唯一的非空 `id`。资源标识按原值比较，路径和别名须由调用方先行规范化。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `grants` | 数组 (1) | 数组 (1) |
| `calls` | 数组 (1) | 数组 (1) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `calls` | `1` | `1` |
| `denied` | `0` | `1` |
| `unused_grants` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
permitgridforge [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

这项离线预检不会调用工具。执行时仍需根据实际资源独立校验权限。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
