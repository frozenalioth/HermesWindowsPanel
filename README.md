# Hermes Windows Panel

> Hermes CLI 的 Windows 桌面启动器 —— 原生运行，无需 WSL

Hermes Windows Panel 是 [Hermes CLI](https://hermes-agent.nousresearch.com) 的 Windows 桌面启动器。直接调用 Windows 原生 Hermes CLI，提供 Profile 管理、会话浏览、常用指令一键复制、日志查看、主题切换等功能。首次启动自动检测 Hermes 路径，无需手动配置。

**这是 HermesWSLPanel 的 Windows 原生版**，去掉了 WSL 中间层，Hermes 直接运行在 Windows 上时使用。

## 功能

- 管理多个 Hermes Profile（切换、查看、新建、删除）
- 浏览历史会话列表（搜索、排序、展开消息、删除）
- 一键复制常用 Hermes 指令面板
- 打开 Windows 终端窗口
- 查看 Hermes 日志（agent / errors / gateway）
- Skills 浏览
- MCP 服务器管理
- 网络诊断工具
- 检查 Hermes 更新
- 三套主题：亮色 / 暗色 / 主题蓝

## 环境要求

- Windows 10 或 Windows 11
- [Hermes CLI](https://hermes-agent.nousresearch.com) 已安装在 Windows 上并加入系统 PATH

## 快速开始

### 下载编译好的版本

从 [Releases](https://github.com/你的用户名/HermesWindowsPanel/releases) 页面下载最新的 `Hermes Windows Panel.exe`，双击运行即可。

### 首次启动

1. 第一次打开软件时，会自动弹出设置向导
2. 点击 **「检测 Hermes 位置」** 按钮
3. 程序会自动在系统中找到 Hermes CLI 的路径
4. 确认后保存，即可正常使用

> 如果自动检测失败，请确认 Hermes 已正确安装并添加到系统 PATH。

### 从源码编译

```bash
# 1. 安装依赖
pip install flask pywebview pyinstaller

# 2. 编译
git clone https://github.com/你的用户名/HermesWindowsPanel.git
cd HermesWindowsPanel
build.bat

# 3. 输出文件在 dist/Hermes Windows Panel.exe
```

## 使用说明

### 打开终端
点击右上角 **「打开终端」** 按钮，弹出 Windows 终端窗口。

### 常用指令
点击菜单栏 **「指令」** 按钮，打开常用 Hermes 命令列表。点击 **「复制」** 按钮复制命令，到终端中粘贴执行。

### 切换 Profile
在 Profile 条上点击不同的 Profile 标签切换。点击 **「管理」** 可查看详情或切换模型。

### 主题切换
菜单栏 **「视图」** 中可选亮色 / 暗色 / 主题色，或直接点击菜单栏右侧的快捷按钮。

## 项目结构

```
HermesWindowsPanel/
├── main.py                 # Flask 后端
├── build.bat               # 编译脚本
├── Hermes Windows Panel.spec  # PyInstaller 配置
├── .gitignore
├── frontend/
│   ├── index.html          # 主页面
│   ├── script.js           # 前端逻辑
│   └── style.css           # 样式
└── photos/                 # 图片资源
```

## 技术栈

- **后端**：Python + Flask
- **前端**：纯 HTML / CSS / JavaScript
- **桌面壳**：pywebview（使用系统 WebView2）
- **编译**：PyInstaller
- **环境**：Windows 10/11

## 作者

玉衡飞雪
联系方式：1205638494@qq.com

## 许可

[MIT](LICENSE)
