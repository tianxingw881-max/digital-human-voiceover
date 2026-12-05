---
name: digital-human-voiceover
description: 把文案或录音做成数字人口播 MP4。当用户说“用我的数字人读这段稿子”或“让数字人对口型”时使用。文案由 Fish Audio 克隆音配音，录音保留原声，两种输入都由飞影合成视频。已约定此流程的聊天也可直接接收待制作内容。
---

# 数字人口播工作流

按输入选择制作路径，最终交付可播放的本地 MP4。

| 用户提供 | 处理方式 |
| --- | --- |
| 一段文案 | 用选定的 Fish Audio 音色朗读原文，再把配音交给飞影数字人。 |
| 一段录音 | 把原音频交给飞影数字人，保留说话人的声音和停顿。 |

## 定位项目

默认从技能目录的 `config.local.json` 读取 `project_dir`；没有该文件时，使用当前目录中包含 `.feiying-assets.json` 的项目。项目目录的 `.feiying-assets.json` 记录数字人和声音模型 ID，二者属于不同服务，不能互换。配置样例见 `config.example.json` 和 `project-assets.example.json`。飞影 MCP 地址是 `https://hifly.cc/mcp`，服务名通常为 `feiying`。

## 开始前

读取项目的 `.feiying-assets.json`，用飞影 `list_avatars` 的自有素材筛选确认数字人仍可用。仅文案配音需要检查 Fish Audio。选择项目中的 `fish_voice.py`，若没有则用技能自带的 `scripts/fish_voice.py`，传入 `--id` 指定声音模型，运行 `status` 确认其为 `trained`。已保存的资产失效时重新查询并请用户选择，不擅自换成公版人物或声音。Fish Audio 密钥从本机环境变量 `FISH_API_KEY` 或脚本旁的 `.env` 读取；飞影 OAuth 由 MCP 客户端管理。不得索要、输出或复制凭证。

## 制作

1. **文案输入**：保持用户原文和语气，除非用户要求改写。把文案写入项目 `配音/` 下的 UTF-8 文本文件，调用选定的 Fish Audio 脚本 `speak --id <声音模型ID> --text-file <文案文件> --output <MP3文件>`。不要把 Fish Audio 模型 ID 传给飞影。生成后检查 MP3 可读取、时长合理。
2. **现成音频输入**：保留原音，不做 TTS。使用用户给的本地音频或可访问文件。
3. 对待驱动音频调用飞影 `upload_material` 申请上传地址。该工具只返回 `upload_url`、`content_type`、`file_id`，可能不带 `code` 字段；按这些字段判断是否取得上传信息。用返回的 `content_type` 通过 HTTP PUT 上传原始文件字节。PUT 成功后，才调用 `create_video_by_audio`，传入 `file_id`、已核对的数字人 `avatar` 和简短标题。不要在 PUT 请求中附加飞影 OAuth 凭证，也不要在日志里输出带签名的上传 URL。
4. 用户明确要求制作时，每份文案或音频默认一条视频；明确给多份素材时逐条对应。若只是咨询流程，不提交生成任务。画幅、字幕和模板按本次要求；未指定则使用数字人及接口默认值，不额外创建声音、数字人、封面或测试作品。提交前检查素材、输入与数量，避免重复扣费。

## 跟进与交付

创建成功必须先记录返回的 `task_type` 与 `task_id`，同一任务绝不重复提交。按飞影工具要求每 20 秒用原 ID 查询 `get_task_status`，最多持续 1 小时；完成或失败立即停止。失败时报告原因与任务 ID，不自动重建。积分不足且没有任务 ID 时明确说明未提交；如服务返回购买链接，提供原链接供用户自行决定，不代付。

完成后立即下载返回的临时视频 URL 到项目 `成片/`，采用不覆盖旧文件的名称。检查 MP4 有视频和音频、时长与画面尺寸正常；必要时查看一帧。保存对应的 JSON 任务记录，包含输入文件、配音文件、数字人、任务 ID、状态和成片文件路径，不含凭证或临时签名 URL。最终用绝对路径的 Markdown 媒体标签展示本地 MP4，并简要说明结果。

飞影能力与参数以当前 MCP 工具说明为准；官方参考：[Codex MCP 接入](https://hifly.cc/study/vocation/all/codex-hifly-mcp.html)、[API V2](https://api.hifly.cc/hifly.html)。
