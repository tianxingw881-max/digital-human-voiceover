# 数字人口播工作流

把文案交给 Fish Audio 的已有克隆音配音，再用飞影数字人制作口播视频。给现成音频时，直接用原音驱动数字人。技能会跟进生成任务、下载成片并保存到本地。

## 安装

将本仓库克隆到 `~/.codex/skills/digital-human-voiceover/`，确保入口文件是该目录下的 `SKILL.md`。本技能需要 Python 3、可用的 Fish Audio 账号与克隆音，以及已通过 OAuth 授权的飞影 MCP：`https://hifly.cc/mcp`。

复制 `config.example.json` 为 `config.local.json`，填写本机视频项目的绝对路径。在项目目录中复制 `project-assets.example.json` 为 `.feiying-assets.json`，填入自己的飞影数字人 ID 和 Fish Audio 声音模型 ID。这两个 ID 属于不同服务，不能互换。技能优先使用项目里的 `fish_voice.py`；没有时使用仓库自带的 `scripts/fish_voice.py`。

Fish Audio 密钥仅放在本机的 `FISH_API_KEY` 环境变量中，或放在配音脚本旁的 `.env` 文件中。飞影 OAuth 由 MCP 客户端管理。`config.local.json`、`.env`、素材 ID、配音和视频文件均不应提交到公开仓库。

## 使用

在 Codex 中输入 `$digital-human-voiceover` 并附上文案或音频。若当前聊天已约定使用这套流程，也可以直接发送待制作内容。视频任务可能消耗平台积分；技能只按本次请求创建对应数量的任务。

制作细节见 [SKILL.md](SKILL.md)。
