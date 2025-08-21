
# PDFReader 前端

本项目是 PDFReader (智能PDF阅读器) 的前端部分，基于 Vue 3 和 Element Plus 构建，使用 Vite 作为构建工具。它为用户提供了一个与后端服务交互的现代化、响应式的用户界面。

## ✨ 功能特性

- **PDF 对话**: 与上传的 PDF 文档进行智能对话。
- **提供商与模型管理**: 管理和配置不同的大语言模型提供商及其模型。
- **参数配置**: 调整文档处理策略等系统参数。
- **系统日志**: 查看和监控后端的详细日志。
- **文件上传**: 支持上传 PDF 文件进行处理和分析。
- **响应式布局**: 适配不同屏幕尺寸，提供一致的用户体验。
- **对话转发**: 支持在聊天界面进入“选择模式”，勾选多条消息转发到已有或新建会话；当消息过长或过多时自动摘要。

## 🛠️ 技术栈

- **核心框架**: [Vue 3](https://vuejs.org/)
- **UI 组件库**: [Element Plus](https://element-plus.org/)
- **路由管理**: [Vue Router](https://router.vuejs.org/)
- **状态管理**: [Pinia](https://pinia.vuejs.org/)
- **HTTP 请求**: [Axios](https://axios-http.com/)
- **构建工具**: [Vite](https://vitejs.dev/)
- **图标库**: `@element-plus/icons-vue`

## 🚀 项目设置与运行

### 1. 先决条件

- [Node.js](https://nodejs.org/) (建议版本 18.x 或更高)
- [pnpm](https://pnpm.io/) (推荐使用，也可以使用 npm 或 yarn)

### 2. 安装依赖

克隆项目后，在 `frontend` 目录下打开终端，运行以下命令安装项目所需的依赖：

```bash
npm install
```
或
```bash
pnpm install
```

### 3. 运行开发服务器

安装完依赖后，使用以下命令启动本地开发服务器：

```bash
npm run dev
```
项目将在 `http://localhost:3000` (或另一个可用端口) 上运行（详见 `vite.config.js`）。

**注意**: 本前端项目通过 Vite 的代理功能与后端 API 进行通信。根据 `vite.config.js` 的配置，所有 `/api` 开头的请求都会被代理到 `http://localhost:8000`。因此，在运行前端项目前，请确保后端服务正在 `http://localhost:8000` 上运行。

### 4. 构建生产版本

当需要将项目部署到生产环境时，运行以下命令：

```bash
npm run build
```
该命令会在 `frontend/dist` 目录下生成优化后的静态文件，可用于生产部署。

### 5. 预览生产版本

如果想在本地预览生产构建后的应用，可以运行：

```bash
npm run preview
```

## 📁 项目结构概览

```
frontend/
├── public/              # 公共静态资源
├── src/
│   ├── assets/          # 静态资源 (图片、字体等)
│   ├── components/      # 可复用的 Vue 组件
│   ├── router/          # 路由配置 (index.js)
│   ├── services/        # API 服务和 HTTP 客户端
│   │   ├── api/         # 按模块划分的 API 请求
│   │   └── http/        # Axios 封装
│   ├── stores/          # Pinia 状态管理
│   ├── styles/          # 全局样式
│   ├── views/           # 页面级组件
│   ├── App.vue          # 根组件
│   └── main.js          # 应用入口文件
├── index.html           # HTML 入口
├── package.json         # 项目依赖和脚本配置
└── vite.config.js       # Vite 配置文件
```

## 🧭 使用指南：对话转发

1. 打开任一会话，点击工具栏中的“选择消息”进入选择模式。
2. 勾选需要转发的多条消息（可不连续）。
3. 点击“转发”，在弹窗中选择目标会话或创建新会话，可选“超长自动摘要”。
4. 确认后，消息将追加到目标会话末尾，若触发摘要会生成一条带来源提示的系统消息。

提示：后端按 Token 和数量阈值自动选择“复制”或“摘要”模式，规则见后端 `backend/API.md` 的“对话转发”。
