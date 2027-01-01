<p align="center"><img src="docs/images/banner.png" alt="GridTile — 只数当前打开的窗口并排成网格，再按一次就在原地旋转" width="100%"/></p>

<h1 align="center">GridTile — Windows 一键网格整理</h1>

<p align="center">
  <a href="README.md">한국어</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.es.md">Español</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/platform-Windows-0ea5e9" alt="平台：Windows"/>
  <img src="https://img.shields.io/badge/license-Proprietary-22d3ee" alt="许可证：专有"/>
  <img src="https://img.shields.io/badge/admin-not%20required-b026d3" alt="无需管理员权限"/>
  <a href="https://github.com/sovit79/gridtile/releases"><img src="https://img.shields.io/github/v/release/sovit79/gridtile?color=FF8C1A&label=release" alt="发布版本"/></a>
</p>

Windows 11 砍掉了右键的*并排显示窗口*，GlazeWM、komorebi、FancyZones 等常驻平铺管理器又会永久重构桌面。GridTile 折中：**窗口保持自由，只在按下按钮的瞬间**按当前窗口数铺格 — 3→3 格、4→2×2、5→3+2，无空格；再按一次原地旋转 90°，双击整体还原。

> **💜 支持只要 $0.99** — 安装包在 [Releases](https://github.com/sovit79/gridtile/releases) **免费下载**；满意的话欢迎 [Microsoft Store $0.99 购买](https://apps.microsoft.com/detail/9P6PKGV0WQ3Z)（功能相同）。

- 官网 https://gridtile.xyz · 镜像 https://sovit79.github.io/gridtile/
- 隐私政策 https://gridtile.xyz/privacy.html（零收集：无账号、无分析、无网络调用）
- 姊妹应用：[IconNest](https://github.com/sovit79/iconnest)（桌面图标整理）

## ☕ 赞助（Solana）

```
7ezFFRe8fvEPPFySXcgUZoh9sHWN7De7gDCEVceVgDGm
```

SOL/USDC/USDT 均收此地址（SPL 网络）。**经其他网络发送无法找回**；索要别的地址者都是骗子。

## 截图

<p align="center"><video src="https://github.com/user-attachments/assets/2e2ccd63-d535-4ebf-a110-fd29dfe94d88" width="900" controls muted loop></video></p>
<p align="center"><b>13 个窗口 → 按一次自动成格 → 再按一次原地翻转 → 双击全部还原。只按当前打开的窗口数量切分，没有空格。</b></p>


<p align="center">如果播放器空白，多为广告拦截扩展切断了 GitHub 资源的 S3 跳转 — 试试无痕窗口或 [直接下载](https://sovit79.github.io/gridtile/media/gridtile-demo.mp4|mp4) / [mirror](https://github.com/sovit79/gridtile/releases/download/v1.3.8/gridtile-demo.mp4)</p>

<p align="center"><img src="docs/images/shot-tiled.png" alt="5 个窗口铺成 3+2 网格（右上角按钮可见）" width="900"/></p>

| 再按一次原地旋转（行列互换） | 4 个窗口 2×2 |
|---|---|
| <img src="docs/images/shot-flipped.png" alt="旋转后" width="460"/> | <img src="docs/images/shot-2x2.png" alt="2x2 网格" width="460"/> |
|---|---|
| <img src="docs/images/shot-13-tiled.png" alt="13 个窗口自动分格" width="460"/> | <img src="docs/images/shot-13-flipped.png" alt="13 个窗口翻转后" width="460"/> |

## 一键契约

浮动按钮就是产品的全部：窗口→格子分配自首次按下起全程固定，中途改 z 顺序/焦点也能原样还原；按钮停靠焦点显示器**最小化按钮左侧**。

| 屏幕状态 | 按下之后 |
| --- | --- |
| 窗口自由重叠 | 按数量形状铺成网格（`2x2H`） |
| 已平铺、窗口数不变 | **同一区域网格旋转 90°**（`2x2H → 2x2V`）：2 个左右 ⇄ 上下互换，4 个格子不换只换人，5 个 3+2→2+2+1 |
| 新开或关闭了窗口 | 按新数量重新划分 |
| 双击 | 还原首次按下前的浮动坐标及最大化/最小化全部状态 |

| 操作 | 方式 |
| --- | --- |
| 平铺 / 旋转 | 点击按钮 · 左键点托盘 · `Win+Ctrl+G` |
| 全部还原 | 双击按钮 · 托盘 *Undo* · `Win+Ctrl+Shift+G` |
| 切换布局（均衡 ⇄ 等分） | 托盘 · `Win+Ctrl+Shift+T` |
| 选择平铺目标屏幕 | 托盘 → *Tile on:*（当前屏 → 全部 → #1 → #2 … 循环切换） |
| 调整格子顺序 | 右键按钮 · 托盘 |
| 移动/隐藏按钮 | 拖拽 · 托盘 *Show floating button* |

## 安装

**Windows 10/11，无需管理员。**

```powershell
# 方式 1（推荐）：运行 Releases 的 GridTile-Setup-1.3.6.exe（per-user，免 Python）
# 方式 2：源码运行（Python 3.9+，唯一依赖 Pillow）
git clone https://github.com/sovit79/gridtile.git
cd gridtile
pip install pillow
python -m gridtile
python scripts\autostart.py   # 开机自启
```

## 本机已验证（成败只看产物）

| 主张 | 通过条件 | 观测（2026-12-08） |
| --- | --- | --- |
| 74 个单元测试 | `scripts\test.py` 全部通过 | `74 passed, 0 failed` |
| 真实窗口往返 | `scripts\flipcheck.py`·`clicktest.py`：平铺→旋转→还原→连锁撤销（真实 Win32 坐标） | PASS，各步截图存于 `%APPDATA%\GridTile` |
| 网格精确跟随窗口数 | 1–12 个窗口形状表（`scripts\shapes.py`）+ 竖屏/带鱼屏适配 | 5→3+2；1080×1920 竖屏 3→3 行 |
| 冻结安全 | 所有移动带 `SWP_ASYNCWINDOWPOS`，无响应应用不卡整体 | 代码审查 + clicktest |
| 商店包 | `GridTile_1.3.6.x64.msix` 过 makeappx，test-sign 装→跑→clicktest PASS | 12-07（流程见 `STORE.md`） |

## 设计要点

- **DPI 精确** — 感知 per-monitor-v2，125%/150% 与混合 DPI 多屏均准确。
- **真正的过滤** — 外壳、工具窗口、他桌面 cloaked 窗口、小组件、弹窗按样式/类/进程/DWM cloak 排除。
- **精确撤销** — 记录每窗原始 rect 与最大/最小化标志，还原而非近似。
- **配置** `%APPDATA%\GridTile\config.json` — 非法值回落默认，笔误不致崩溃。

模块划分、配置表、CLI、故障排查及对比表见 [README.en.md](README.en.md)。

## 许可证

专有许可（保留所有权利）— 源代码仅公开供查看与参考；未经事先书面许可，禁止复制、修改、分发、转售或创作衍生作品。商店购买是自愿支持。
