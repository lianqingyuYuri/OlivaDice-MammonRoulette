# MammonRouletteServer

恶魔轮盘赌插件使用的强化学习桥接服务。插件通过 HTTP 调用本服务，由服务加载模型并
返回动作索引。

## 目录结构

```text
MammonRouletteServer/
├─ server.py                 # Flask 服务入口
├─ protocol.py               # HTTP 契约常量
├─ build_exe.ps1             # 打包为单文件 exe 的脚本
├─ bots/
│  ├─ registry.py            # agent 注册与分发
│  └─ template_bot/                  # BOT 的推理实现
│     ├─ agent.py
│     ├─ features.py
│     └─ policy.py
```

## 依赖

运行时依赖：

```text
flask
torch
numpy
```

只打包推理环境，不包含训练、插件、OlivOS 等无关代码。

## 源码运行

在 `MammonRouletteServer` 目录下运行：

```powershell
python server.py
```

命令行参数：

```powershell
python server.py --host 127.0.0.1 --port 8080 --model-dir plugin/data/MammonRoulette/botModel
```

服务会读取 exe（或 `server.py`）所在目录的 `config.ini`：

```ini
[bridge]
host = 127.0.0.1
port = 8080
timeout = 10

[dir]
botModelDir = plugin/data/MammonRoulette/data/botModel
```

`config.ini` 以及上述配置项均为必需。文件不存在、配置项缺失或值无效时，
服务会报错并取消启动，不会使用默认值。

命令行参数优先于 `config.ini`。部署后应将服务放在
`plugin/data/MammonRoulette/MammonRouletteServer.exe`。

## 模型

模型从 `botModelDir` 中读取，文件名为 BOT 名：

```text
plugin/data/MammonRoulette/botModel/template_bot
```

模型不存在时会使用随机策略并打印提示，便于没有训练模型时先跑通服务。

## 打包 exe

在仓库根目录执行：

```powershell
powershell -ExecutionPolicy Bypass -File MammonRouletteServer\build_exe.ps1
```

## HTTP 契约

### `POST /act`

请求：

```json
{
  "bot_model": "template_bot",
  "state": {
    "mode_name": "道具",
    "players": [
      {
        "id": "p0",
        "hp": 5,
        "actions": 1,
        "props": [],
        "effects": [],
        "is_shooter": true,
        "is_dead": false
      }
    ],
    "ammo_live": 1,
    "ammo_blank": 1,
    "bullet": -1
  },
  "actions": [
    {"kind": "shoot", "prop": null, "slot": -1},
    {"kind": "use_prop", "prop": "锯子", "slot": 0}
  ]
}
```

成功响应：

```json
{"index": 0}
```

失败响应为非 200：

```json
{"error": "错误原因"}
```

### `GET /health`

```json
{
  "ok": true,
  "bot_models": ["template_bot"],
  "model_dir": "plugin/data/MammonRoulette/botModel"
}
```
