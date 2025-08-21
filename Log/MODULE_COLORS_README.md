# 日志模块颜色映射说明

## 分层日志颜色系统

前端现在支持基于模块的分层颜色高亮显示，不同的模块将显示不同的颜色标签，便于快速识别日志来源。

## 颜色映射

### 🔵 **主要编排器** (Primary - 蓝色渐变)
- **Workflow Orchestrator** - 工作流编排器，主控制器
- **AAAI Strategy** - AAAI论文下载策略
- **ACM Strategy** - ACM数字图书馆下载策略

### 🟢 **AI/ML处理模块** (Success - 绿色渐变)
- **LLM Extractor** - 大语言模型文本提取器
- **arXiv Strategy** - arXiv论文下载策略

### 🟠 **文件处理模块** (Warning - 橙色渐变)
- **PDF Converter** - PDF文档转换器
- **CORE Strategy** - CORE学术搜索引擎策略
- **IEEE Strategy** - IEEE Xplore下载策略

### 🔴 **数据库模块** (Danger - 红色渐变)
- **Neo4j Graph** - Neo4j图数据库操作
- **NeurIPS Strategy** - NeurIPS会议论文下载策略

### ⚪ **数据管理模块** (Info - 灰色渐变)
- **Duplicate Checker** - 重复检查器
- **CVF Strategy** - CVF (Computer Vision Foundation)下载策略
- **System** - 系统模块
- 其他通用策略模块

### 🟣 **爬虫模块** (Crawler - 紫色渐变)
- **Paper Crawler** - 论文爬虫，具有独特的紫色渐变样式

## 视觉特效

### 渐变效果
所有标签都使用现代化的渐变背景，提供更好的视觉体验：
- 主色调渐变至lighter版本
- 增强的字体重量 (font-weight: 500)
- 移除原始边框，使用纯色填充

### 交互效果
- **Hover效果**: 鼠标悬停时标签会轻微放大 (scale: 1.05)
- **阴影效果**: 悬停时添加柔和阴影
- **平滑过渡**: 所有动画使用 0.3s ease 过渡

## 使用效果

在实际使用中，日志流将显示清晰的层级关系：

```
🔵 Workflow Orchestrator → 🟣 Paper Crawler → 🟢 arXiv Strategy
🔵 Workflow Orchestrator → 🟢 LLM Extractor  
🔵 Workflow Orchestrator → 🟠 PDF Converter
🔵 Workflow Orchestrator → 🔴 Neo4j Graph
```

这种分层颜色系统让用户能够：
1. **快速识别**: 一眼看出日志来自哪个功能模块
2. **追踪流程**: 清楚看到工作流的执行路径
3. **问题定位**: 快速定位特定模块的问题
4. **视觉舒适**: 不同颜色避免视觉疲劳

## 技术实现

颜色映射基于模块名的智能匹配，支持：
- 大小写不敏感匹配
- 关键词包含匹配
- 优先级排序 (先匹配更具体的模块名)
- 默认回退机制

该系统与后端的分层日志上下文管理系统完美配合，提供端到端的日志可视化解决方案。