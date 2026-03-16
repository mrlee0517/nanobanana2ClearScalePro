# ClearScale Pro (Gemini 图像放大修复)

这是一个可直接运行的 Web 应用：
- 上传图片
- 选择 `Gemini 3 Pro` 或 `Gemini 3.1 Flash`
- 选择目标输出分辨率：`4K / 8K / 12K`
- 调用 Gemini API 做图像修复与放大，并输出结果图片

> 说明：受模型能力限制，AI 放大/修复属于“内容保持优先”的智能增强，不保证像传统超分模型那样逐像素还原。应用已通过提示词约束“尽量不改变原始内容”。

## 1. 环境要求

- Python 3.10+
- 可用的 Gemini API Key

## 2. 安装

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 3. 配置

```bash
cp .env.example .env
# 编辑 .env，填入 GEMINI_API_KEY
```

也可以直接在启动前导出环境变量：

```bash
export GEMINI_API_KEY="你的key"
```

## 4. 模型映射说明（重要）

UI 中展示的是产品化名称：
- `Gemini 3 Pro`
- `Gemini 3.1 Flash`

实际调用的 API 模型 ID 可通过环境变量覆盖：

```bash
export GEMINI_MODEL_PRO="gemini-2.5-pro"
export GEMINI_MODEL_FLASH="gemini-2.5-flash-image-preview"
```

如果你使用的账户/区域下模型 ID 不同，请修改这两个变量，避免出现 `not found`。

## 5. 运行

```bash
python app.py
```

浏览器打开：

- `http://127.0.0.1:5000`

## 6. 使用流程

1. 上传图片。
2. 选择模型（质量优先选 Pro，速度优先选 Flash）。
3. 选择目标分辨率（4K/8K/12K）。
4. 点击“开始放大与修复”。
5. 处理完成后可直接下载 PNG 结果。

## 7. 关键实现说明

- 后端：Flask
- 模型调用：`google-genai` SDK，`generate_content` 图片模态
- 安全策略：提示词强约束“不可新增/删除主体，不改变构图与颜色风格”
- 输出策略：模型返回图像后，使用 Pillow 二次 resize，确保输出画布严格匹配 4K/8K/12K
- 错误处理：当模型/接口路径错误（如 404/not found）时，返回更直观的错误信息

## 8. 常见问题

### Q1: 为什么处理很慢？
高分辨率 + 图像修复属于高算力任务，尤其是 8K/12K，会明显更慢。

### Q2: 为什么结果可能与原图有轻微差异？
生成式模型不是传统超分网络，虽然提示词要求保持内容，但仍可能出现轻微纹理或局部风格变化。

### Q3: 为什么预览区域显示失败？
新版前端已改为显式提示，不会出现浏览器默认破图 `not found` 文案；若仍失败请重新选择文件并再次上传。

### Q4: 生产可用建议
- 增加任务队列（如 Celery/RQ）
- 增加登录和调用配额
- 对上传大小、格式与并发做更严格限制
