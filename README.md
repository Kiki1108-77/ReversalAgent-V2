# ReversalAgent V2.0 · 智能体何时该放下旧经验？

[十页项目报告](report/ReversalAgent-V2.pdf) · [离线实验室](dashboard/index.html) · [逐题档案](results/)

两条经验合用能纠正错误，也可能只是重复同一种帮助。项目用逐题配对试验估计组合的交互值，并单独检查不同情境是否应交换优胜策略。若某组内的候选没有超过无经验策略，就允许停用提示。学习改变经验库和选择策略，不改模型参数。

## 离线复核

解压后在本目录用 Python 3.10+ 运行，无需第三方库、网络或密钥。保留默认断言检查。

~~~shell
python main.py
python -m unittest
python controls.py
python sensitivity.py
~~~

双击 dashboard/index.html 可切换任务、回放学习进度、查看规则和交互区间、逐题对比、检查成本和受控实验。网页自包含，托管平台只显示源码时请下载后打开。python build_dashboard.py 重建页面。安装 Node.js 后可用 node tests/dashboard.cjs 检查离线视图。

## 独立测试结果

| 方法 | GSM8K | SVAMP | HotpotQA F1 | AIME |
|---|---:|---:|---:|---:|
| 无经验 | 50.00% | 75.00% | 59.64% | 0% |
| 全部反思 | 50.00% | 75.00% | 51.79% | 0% |
| 最近反思 | 45.00% | 85.00% | 61.79% | 0% |
| 相似检索 | 50.00% | 85.00% | 56.79% | 0% |
| ACE 适配版 | 50.00% | 85.00% | 51.79% | 0% |
| Self-Refine 单轮版 | 50.00% | 90.00% | 61.79% | 0% |
| V2 | 50.00% | 75.00% | 59.64% | 0% |

每个基准 6 道经验生成题、24 道策略学习题、20 道留出题。V2 在 SVAMP 选 B，其余选空，四项均与无经验组持平。公开数据两种反转判据均未触发。HotpotQA 领先 ACE 的 7.86 个百分点中有 5 个来自年份格式差异。AIME 学习题未提供有效得分差异。受控实验只验证逻辑，不能外推到真实任务。

## 方法与文件

- core/seed.py、memory.py 依次解题、反思、整理、过滤数字与重复、更新容量为四的经验库。每条已展示规则获得共享反馈，不能把它解释成独立因果贡献。ACE 是课堂架构适配版，并非原论文完整复现。
- experiment.py 按题型归纳两条候选，四组配对验证。core/policy.py 在每类至少 12 题时检查交互及胜负反转，区间须严格异号。选择完成后才执行留出测试，绝不根据测试分数改策略。
- refine.py 在无经验初答上进行一轮自我反馈和改答。main.py 与 core/analysis.py 重新评分并复算冻结决策、消融、成本。相同配置共用模型输出。完整成本按各方法单独运行计，共享样本的整套建库成本也计入反思类方法，不能跨行累加。
- results 下每个任务一个 JSON 文件，含目标答案、预测值、反思与版本、学习顺序、逐次调用用量汇总。分析时不含原始对话和密钥。protocol/exclude.json 排除 V1 使用过的题号。
- controls.py 是独立构造，sensitivity.py 是年份写法的事后分析。make_report.py 在 Windows 微软雅黑与 PyMuPDF 1.28 环境下重建报告，正文对应归档实验。

## 从公开原题核验

~~~shell
python fetch.py
python main.py --verify-labels
~~~

fetch.py 校验固定 SHA-256。若课堂 Gitee 的 raw 下载不可用，可把提交 984fdc7 的 aime_full.json 原文件放在 data/ 下再校验。数学题使用受限四则运算，问答使用老师的 BM25 前三段和归一化词级 F1。三类数学题按数值匹配。各任务各类配额固定，GSM8K 和 HotpotQA 只取文件前缀，SVAMP 和 AIME 使用自定义划分，不能当作整套官方榜单。

## 重新调用模型（可选）

在本机设置环境变量 GLM_API_KEY 后运行以下命令。它们会向智谱发送公开题目及相关文本，产生调用并可能计费。默认 glm-4-flash，温度 0.2，最多 240 输出 tokens。格式错误可重试一次，网络超时额外重试，统计只计成功返回用量的调用。模型服务可能改变，结果不保证完全相同。

~~~shell
python experiment.py --live
python refine.py --live
python main.py --fresh --verify-labels
~~~

缓存存入 cache/，同配置中断可续跑。新跑分不覆盖归档。仅跑一个任务可依次使用 python experiment.py --live --dataset gsm、python refine.py --live gsm 和 python main.py --fresh --dataset gsm。

## 出处

[老师仓库](https://gitee.com/jswrt/class-20261222) 提供 AIME 与原始 core/task_hotpotqa.py。[GSM8K](https://github.com/openai/grade-school-math)、[SVAMP](https://github.com/arkilpatel/SVAMP)、[HotpotQA](https://www.modelscope.cn/datasets/OpenDataLab/HotpotQA) 提供公开题源。方法参考 [ACE](https://arxiv.org/abs/2510.04618)、[MeClear](https://arxiv.org/abs/2609.09115)、[SkillDAG](https://arxiv.org/abs/2606.03056)、[Self-Refine](https://arxiv.org/abs/2303.17651)。项目由 AI 辅助编程和撰写。
