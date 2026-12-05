# 数字人口播工作流

给 Codex 一段稿子，你选定的飞影数字人就能用 Fish Audio 克隆音读出来。已经录好声音时，直接把录音交给数字人对口型。两种方式都会把 MP4 保存到项目的 `成片/` 目录。

## 用文案做口播

配置好声音和人物后，在 Codex 中发送下面这句话即可制作一条视频。

```text
$digital-human-voiceover 用我的数字人读这段稿子：今天教你一个拍视频的小技巧。先录一句话，听一听房间里有没有回声，再开始正式录制。
```

技能会保留原文，用 Fish Audio 配音，将 MP3 存入 `配音/`，再用这段声音驱动飞影数字人。

## 用录音做口播

附上音频文件，同时发送下面的请求。

```text
$digital-human-voiceover 用附件里的录音做一条数字人口播视频，保留我的原声和停顿。
```

技能会直接使用这段录音。两种制作方式都会在飞影返回任务 ID 后跟进同一个任务，完成时给出本地成片链接。飞影生成视频可能消耗账户积分。

## 首次安装与配置

1. 将技能安装到本机的 Codex 技能目录。

   ```sh
   git clone https://github.com/tianxingw881-max/digital-human-voiceover.git ~/.codex/skills/digital-human-voiceover
   ```

2. 按[飞影的 Codex 接入说明](https://hifly.cc/study/vocation/all/codex-hifly-mcp.html)授权飞影 MCP，然后让 Codex 查询账户里的自有数字人。
3. 在技能目录复制 `config.example.json` 为 `config.local.json`，将 `project_dir` 填为视频项目的绝对路径。把 [project-assets.example.json](project-assets.example.json) 复制到该项目，命名为 `.feiying-assets.json`，在 `avatar.id` 填入飞影数字人 ID。
4. 使用文案配音时，还需 Python 3 和已有的 Fish Audio 克隆音。在 `voice.id` 填入 Fish Audio 声音模型 ID，并在本机设置 `FISH_API_KEY`。配音脚本也支持从脚本旁的 `.env` 读取密钥。使用现成录音可跳过这一步。

本机配置和密钥应保存在本地。完整的素材选择、任务跟进与成片检查步骤见 [SKILL.md](SKILL.md)。
