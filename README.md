# LLM2LTL: Natural Language to Provably Safe Robot Control

**用自然语言指挥机器人，获得数学可证明的安全保障**

> 这是一个创新的工程框架，将大语言模型（LLM）的语义理解能力与形式化验证方法（Formal Methods）的数学严谨性完美结合，实现从自然语言到可证明安全控制的零门槛自动化。

## 核心价值主张

**不是让LLM写代码，而是用概率性的模型去驾驭确定性的数学逻辑。**

- **正确性 (Correctness)**: 生成的控制器在数学上保证安全，只要环境假设成立，机器人绝对不会违反规则
- **鲁棒性 (Robustness)**: 通过中间表示层和验证闭环，防止LLM产生不可用的逻辑
- **可解性 (Realizability)**: 自动反馈和约束放松机制，像人类工程师一样"协商"直到找到可行方案

## 快速示例

```bash
# 用户输入
"机器人在仓库的A区和B区之间巡逻，避开危险区C，电量低时必须去充电桩"

# 系统自动处理
Input → LLM语义理解 → GR(1)规范生成 → TuLiP合成 → 可执行控制器

# 输出
✓ 生成状态机控制器（数学可证明永不违反安全约束）
✓ 可直接部署到ROS/嵌入式系统
```

## 系统架构

```
┌─────────────┐
│ 自然语言输入 │
└──────┬──────┘
       ↓
┌──────────────────┐
│ 符号锚定 (RAG)    │ ← 防止LLM幻觉
└──────┬───────────┘
       ↓
┌──────────────────┐
│ LLM (GPT-5)      │ ← 语义→逻辑翻译
└──────┬───────────┘
       ↓
┌──────────────────┐
│ 中间表示层 (IR)   │ ← 强制GR(1)结构
└──────┬───────────┘
       ↓
┌──────────────────┐
│ 语法校验         │ ← 快速失败
└──────┬───────────┘
       ↓
┌──────────────────┐
│ TuLiP求解器      │ ← 策略合成
└──────┬───────────┘
       ↓
    成功？─→ 输出控制器
       ↓ 否
┌──────────────────┐
│ 反例分析         │
└──────┬───────────┘
       ↓
  [反馈到LLM重试]
```

## 为什么选择这个架构？

### 传统方法的困境

1. **纯LLM方案**: 输出不可靠，无法保证安全性
2. **纯形式化方法**: 学习门槛高，普通用户无法使用
3. **混合但无闭环**: LLM生成错误规范后无法自动修正

### 我们的解决方案

通过**反例驱动的自动修正闭环**，将"写出无解LTL"的责任从用户转移到系统：

```
以前: 用户写错 → 程序崩溃 → 用户困惑
现在: 用户描述 → 系统发现问题 → 自动分析反例 → 自动修正 → 输出可行方案
```

## 技术亮点

| 特性 | 实现方式 | 解决的问题 |
|-----|---------|-----------|
| 符号锚定 | RAG注入变量上下文 | 防止LLM创造不存在的变量/动作 |
| 结构化约束 | 强制GR(1) JSON Schema | 避免双指数复杂度，保证多项式时间求解 |
| 最小约束原则 | 特制Prompt策略 | 防止过度约束导致无解 |
| 反例翻译 | Counter-Strategy分析 | 将数学报错转化为LLM可理解的修正建议 |
| 自愈闭环 | 最多N次迭代修正 | 实现"100%求解成功率" |

## 快速开始

### 环境要求

```bash
Python >= 3.8
TuLiP >= 1.5.1
OpenAI API Key (或其他兼容LLM)
```

### 安装

```bash
git clone https://github.com/your-repo/LLM2LTL
cd LLM2LTL
pip install -r requirements.txt
```

### 运行示例

```python
from llm2ltl import LTLSynthesizer

# 初始化系统
synth = LTLSynthesizer(
    env_vars={'location': ['A', 'B', 'C'], 'battery': [0, 100]},
    sys_vars={'action': ['move', 'charge', 'wait']}
)

# 自然语言输入
task = "在A和B之间巡逻，避开C区，电量低于20时必须充电"

# 自动合成控制器
controller = synth.synthesize(task, max_retries=5)

# 部署
controller.save("robot_controller.py")
```

## 项目文档

- [详细技术方案 (plan.md)](./plan.md) - 完整的架构设计、数据结构、Prompt策略
- [示例代码](./examples/) - 各类机器人任务的示例
- [API文档](./docs/api.md) - 完整的API参考

## 适用场景

- 移动机器人路径规划
- 无人仓储调度
- 自动驾驶决策逻辑
- 智能家居控制策略
- 无人机任务规划
- 任何需要**安全保证**的自主系统

## 学术贡献

本项目的核心思想适合作为以下方向的研究课题：

1. **LLM + Formal Methods融合** - 如何让概率模型驾驭确定性逻辑
2. **人机协同的规范工程** - 通过反例实现自动协商
3. **可解性工程** - 系统化解决形式化方法的"无解"问题

详见 [plan.md](./plan.md) 中的深度分析章节。

## 许可证

MIT License

## 引用

如果本项目对您的研究有帮助，请引用：

```bibtex
@software{llm2ltl2024,
  title={LLM2LTL: Natural Language to Provably Safe Robot Control},
  author={Your Name},
  year={2024},
  url={https://github.com/your-repo/LLM2LTL}
}
```

## 联系方式

- Issue Tracker: https://github.com/your-repo/LLM2LTL/issues
- Email: your.email@example.com

---

**核心理念**: 将"写出无解LTL"的责任从用户转移到系统，实现真正的零门槛形式化验证。
