# light-llm: FreeCAD 代码生成最小学生模型

## 快速开始（Windows / CPU）

- 安装依赖（CPU 版 PyTorch）：
  - `py -m pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu`

- 训练学生模型（字符级 Transformer）：
  - `py -m freecad_llm.train --steps 800`

- 剪枝与动态量化（减小模型体积）：
  - `py -m freecad_llm.prune_quantize`

- 推理生成 FreeCAD 代码（示例）：
  - `py -m freecad_llm.infer "创建一个长方体 长10 宽5 高3"`

## 功能概述

- `freecad_llm/model.py` 极小字符级 Transformer 学生模型（2 层、4 头、嵌入 128）
- `freecad_llm/train.py` 监督训练与导出词表、权重
- `freecad_llm/prune_quantize.py` 线性层剪枝 + 动态量化（qint8）
- `freecad_llm/infer.py` 推理脚本（规则优先 → 数据集匹配/相似度 → 模型回退）
- `freecad_llm/rules.py` 中文指令解析（中文数字/单位、草图约束与拉伸、路径扫掠、布尔链式、装配定位、批量导出）
- 示例生成脚本：
  - `freecad_llm/gen_example.py` 简单盒体示例，保存 `C:/temp/llm_model.FCStd`
  - `freecad_llm/gen_optimized2.py` 圆角与贯穿孔优化示例，保存 `C:/temp/llm_model_optimized.FCStd`

## 产物与路径

- 训练输出目录：`artifacts/`
  - `student.pt` 学生模型权重
  - `student_pruned_quantized.pt` 剪枝 + 动态量化模型
  - `vocab.json` 字符表（`stoi`/`itos`）

## 复杂指令示例

- 草图拉伸：
  - `py -m freecad_llm.infer "创建一个矩形草图 长40 宽20 并拉伸高度15"`
- 布尔并集：
  - `py -m freecad_llm.infer "将Box与Cylinder并集"`
- 倒圆：
  - `py -m freecad_llm.infer "给Box所有边倒圆 半径2"`
- 装配定位：
  - `py -m freecad_llm.infer "装配定位Box 到 X二十 Y-5 Z3 并绕Z轴旋转三十五度"`
- 批量导出：
  - `py -m freecad_llm.infer "批量导出全部为STEP到C:/temp/all.step"`

## 注意事项

- FreeCAD 脚本运行与 GUI 打开示例：
  - 使用 `FreeCADCmd.exe` 执行 Python 脚本生成 `.FCStd`，再用 FreeCAD GUI 打开该文件
- Linux CI 环境不包含 FreeCAD，工作流仅做训练/量化/推理文本校验（不运行 FreeCAD）

