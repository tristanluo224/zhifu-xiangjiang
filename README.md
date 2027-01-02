# 智赋香江｜长者反诈 AI 助手

CLYM · 香港 AI Agent Challenge · 公开赛道学生组

我们希望让香港长者收到可疑短信时，能看懂哪里可疑、依据是什么、下一步怎样核实。

#1 线上可交互演示（免登录，仅限虚构测试）**：https://zhifu-xiangjiang-clym.streamlit.app ｜ **公开主仓库（含完整高保真前端 `design/apple-prototype/` 与离线验证套件）**：https://github.com/tristanluo224/zhifu-xiangjiang。

[一页接口草案](SPEC.md) · [如何提交改动](CONTRIBUTING.md)


## 第一次运行

已有本地仓库可直接进入项目根目录。本仓库已设为公开，可直接克隆：

```sh
git clone https://github.com/tristanluo224/zhifu-xiangjiang.git
cd zhifu-xiangjiang
```

## 本地开发环境

本机已验证 Python 3.13、Git 和 Streamlit。Windows PowerShell 下在项目根目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1
```

在浏览器打开终端显示的本地地址，按 `Ctrl+C` 停止服务。录制前确认服务只绑定本机。

### 第一次演示

1. 保留默认邮政示例，按「開始檢查」。确认高风险、案例 HK-SCAM-0002、三项工具完成与模拟提醒。
2. 切换到正常通知，再点检查。卡片应消失。也可以选择需核实与无法判断两种场景。
3. 改写为虚构内容，确认旧结果消失，重新点检查。

[高风险截图](ui/screenshots/mock_high.png) · [正常通知截图](ui/screenshots/mock_normal.png) · [转帐 caution 安全网截图](ui/screenshots/mock_caution.png) · [验收与联调](tests/e2e/README.md)

C round 2 + 初赛冲刺升级：主线 Streamlit 新增「可疑點放大鏡（不回显敏感个资）」「一步一步做可勾选行动清单」「特大字體开关」「中文脱敏计数回执」以及「家人守護卡」下载；A 模块已从根源修复粤语「换号＋急用钱＋转账＋唔好打」高危识别，C 侧 caution 保留为纵深二审安全网。详见 [ui/README](ui/README.md) 与一键验收脚本 [scripts/run_all_checks.py](scripts/run_all_checks.py)。

文字演示无需联网或密钥。根依赖不含 `edge-tts`。若另装 [语音依赖](voice/requirements.txt)，点击播放会向外部服务发送固定粤语短提示。纯离线演示保留文字提示，不启用联网语音。

页面通过后端读取模型配置。离线演示请使用无 .env 的干净副本，设置 MODEL_PROVIDER=mock。不要提交密钥。

macOS / Linux 可用以下命令启动。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```
