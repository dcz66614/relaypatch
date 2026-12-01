# 来源索引与阅读记录

研究基线：2026-11-21。共 **89 条来源记录**，涵盖论文、原厂文档、仓库文件、元数据、issue、论坛与产品公告；这不是同等数量的论文或独立证据。精确URL去重后为 88 个，不按这个数推断研究覆盖率。

## 如何使用

- L：论文研究流；E：生态、协议和代码研究流；P：产品、需求和商业研究流；R：根代理补读；D：技术审阅补读。
- 六篇核心论文 L01–L06 阅读了可提取的完整正文和附录。图片内容、外部补充和复现实验不因全文提取而自动完成。
- R06/R07 补充了 L17/L16 的官方摘要核对；原始子任务记录保留当时未阅读状态，避免改写过程证据。
- README/官方公告为作者陈述；静态代码阅读不证明性能；论坛和issue是问题线索。没有把作者指标当作本项目指标。
- 完整原始资料没有随包再分发；本目录仅包含引用、原创摘要、阅读范围和公开仓库元数据。
- 文件名 all_sources.json 可供 Muse 机器读取；reading_log.csv 可供筛选；repository_snapshot.json 保存 15 个仓库的快照值。

## 阅读层级

“完整”只针对明确的文件或页面；“重点章节”不代表整份文档；“检索摘要”只适合发现线索；“候选未读”不作为结论的详细事实依据。许可证和最新接口需在实施前重新核查。

## 论文与隐空间机制

| ID | 来源 | 实际阅读范围 |
| --- | --- | --- |
| L01 | [Latent Collaboration in Multi-Agent Systems](https://arxiv.org/html/2511.20639v4) | full_extracted_text_including_proofs_and_appendices |
| L02 | [Swarm Telepathy: Prefill-Free KV-Cache Transfer Across Families](https://arxiv.org/html/2610.15095) | full_extracted_text_including_appendices |
| L03 | [Dual-Cache Latent Space Communication between Heterogeneous Language Models](https://arxiv.org/html/2608.20617) | full_extracted_text_including_appendix_tables |
| L04 | [Think Before You Speak: Enabling Training-Free Latent Communication Between Language Models](https://arxiv.org/html/2610.16165) | full_extracted_text_including_appendix |
| L05 | [LatCom: Cross-Agent Latent Compression for Efficient Multi-Agent Collaboration](https://aclanthology.org/2026.emnlp-main.1068.pdf) | full_extracted_pdf_text_including_appendices |
| L06 | [Beyond Tokens: A Unified Framework for Latent Communication in LLM-based Multi-Agent Systems](https://arxiv.org/html/2606.05711) | full_extracted_text_including_tables_and_appendices |
| L07 | [Let Models Speak Ciphers: Multiagent Debate through Embeddings](https://proceedings.iclr.cc/paper_files/paper/2024/file/e444859b2a22df6b56af9381ad1e9480-Paper-Conference.pdf) | abstract_introduction_methods_and_limitations_selected_excerpts |
| L08 | [Training Large Language Models to Reason in a Continuous Latent Space](https://arxiv.org/html/2412.06769v4) | abstract_method_training_inference_and_conclusion |
| L09 | [Cache-to-Cache: Direct Semantic Communication Between Large Language Models](https://arxiv.org/html/2510.03215) | abstract_methods_discussion_limitations_reproducibility |
| L10 | [DroidSpeak: KV Cache Sharing Across Fine-tuned Model Variants](https://www.microsoft.com/en-us/research/publication/droidspeak-kv-cache-sharing-for-efficient-multi-llm-serving/) | official_page_and_search_extracted_methods_results_limitations |
| L11 | [KVCOMM: Online Cross-context KV-cache Communication for Efficient LLM-based Multi-agent Systems](https://github.com/FastMAS/KVCOMM) | README_and_abstract_excerpts |
| L12 | [KVComm: Enabling Efficient LLM Communication through Selective KV Sharing](https://arxiv.org/abs/2510.03346) | paper_search_excerpts_and_cross_reference |
| L13 | [Gen-Verse/LatentMAS](https://github.com/Gen-Verse/LatentMAS) | README_search_result_excerpts |
| L14 | [Ar-Kareem/SwaT](https://github.com/Ar-Kareem/SwaT) | README_search_result_excerpts |
| L15 | [See What I See, Know What I Think: Dense Latent Communication Across Heterogeneous Agents](https://arxiv.org/html/2606.13594) | discovered_from_primary_SwaT_reference_and_search_results |
| L16 | [HyLaT](https://arxiv.org/abs/2605.25421) | not_read_in_this_workstream |
| L17 | [ProtocolBench / ProtocolRouter](https://proceedings.mlr.press/v306/du26l.html) | not_read_in_this_workstream |

## 仓库、协议与接口

| ID | 来源 | 实际阅读范围 |
| --- | --- | --- |
| E01 | [LatentMAS README](https://github.com/Gen-Verse/LatentMAS/blob/main/README.md) | 完整README；未由本子任务复现论文实验 |
| E02 | [AVP Python README](https://github.com/VectorArc/avp-python/blob/main/README.md) | 完整README |
| E03 | [AVP Benchmarks](https://github.com/VectorArc/avp-python/blob/main/docs/BENCHMARKS.md) | 完整基准文档 |
| E04 | [AVP compatibility resolver implementation](https://github.com/VectorArc/avp-python/blob/main/src/avp/handshake.py) | 完整实现文件静态阅读 |
| E05 | [AVP vocabulary projection implementation](https://github.com/VectorArc/avp-python/blob/main/src/avp/rosetta/project.py) | 完整实现文件静态阅读 |
| E06 | [AVP quality gate implementation](https://github.com/VectorArc/avp-python/blob/main/src/avp/rosetta/quality.py) | 完整实现文件静态阅读 |
| E07 | [AVP JSON fallback and context store](https://github.com/VectorArc/avp-python/blob/main/src/avp/fallback.py) | 完整fallback.py及context_store.py |
| E08 | [AVP specification README](https://github.com/VectorArc/avp-spec/blob/main/README.md) | 完整README，未读全部子规范 |
| E09 | [GibberLink README](https://github.com/PennyroyalTea/gibberlink/blob/main/README.md) | 完整README |
| E10 | [LeanCTX README](https://github.com/yvgude/lean-ctx/blob/main/README.md) | 重点章节：定位、四层、multiagent、usage/shadow、benchmark、许可；非所有链接全文 |
| E11 | [LeanCTX context capsule implementation](https://github.com/yvgude/lean-ctx/blob/main/rust/src/core/context_capsule.rs) | 数据结构/规范化/校验/签名/权限实现完整阅读；测试区部分阅读 |
| E12 | [A2A Protocol specification](https://a2a-protocol.org/latest/specification/) | 引言、概念、任务操作、Part/Artifact、扩展协商与版本章节；非全规范逐字阅读 |
| E13 | [MCP specification repository README](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/README.md) | 完整README |
| E14 | [Prompt Embedding Inputs](https://docs.vllm.ai/en/latest/features/prompt_embeds/) | 完整正文，忽略导航 |
| E15 | [LMCache README](https://github.com/LMCache/LMCache/blob/dev/README.md) | 完整README |
| E16 | [LMCache issue 6085](https://github.com/LMCache/LMCache/issues/6085) | 完整issue正文和状态；没有评论 |
| E17 | [TOON README](https://github.com/toon-format/toon/blob/main/README.md) | 定位、所有格式/不适用条件、基准概览、CLI与生态；未逐项核对所有数据样本 |
| E18 | [LLMLingua README](https://github.com/microsoft/LLMLingua/blob/main/README.md) | 完整README |
| E19 | [OpenAI Python completion request schema](https://github.com/openai/openai-python/blob/main/src/openai/types/completion_create_params.py) | 参数定义前95行 |
| E20 | [OpenAI Python Responses request schema](https://github.com/openai/openai-python/blob/main/src/openai/types/responses/response_create_params.py) | 前250行相关输入/缓存/状态定义 |
| E21 | [Claude Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) | 缓存机制、自动/显式、前缀、TTL、breakpoint/成本关键章节；非全长文逐字阅读 |
| E22 | [Claude Thinking and Messages API](https://platform.claude.com/docs/en/build-with-claude/thinking) | 官方检索相关完整段落，未全文 |
| E23 | [Gemini Context caching](https://ai.google.dev/gemini-api/docs/generate-content/caching) | 完整正文 |
| E24 | [SGLang server arguments / input embeds issues](https://docs.sglang.ai/advanced_features/server_arguments.html) | 官方相关段落+issue检索摘录 |
| E25 | [NVIDIA Dynamo disaggregated serving](https://docs.nvidia.com/dynamo/knowledge-base/concepts/system-architecture/disaggregated-serving) | 官方架构相关完整段落 |
| E26 | [AgentPrune README](https://github.com/yanweiyue/AgentPrune/blob/main/README.md) | 完整README |
| E27 | [AgentDropout README](https://github.com/wangzx1219/AgentDropout/blob/main/README.md) | 完整README |
| E28 | [AutoGen README / repository metadata](https://github.com/microsoft/autogen/blob/main/README.md) | 前100行+GitHub API metadata |
| E29 | [Signed Handoff Context for Agentic Dialogs](https://datatracker.ietf.org/doc/draft-srivastava-agentproto-handoff-context/) | 摘要、前言、目录和范围摘录；未全文 |

## 需求、构思方法与商业案例

| ID | 来源 | 实际阅读范围 |
| --- | --- | --- |
| P01 | [How to Get Startup Ideas](https://www.paulgraham.com/startupideas.html) | full_extracted_main_and_notes |
| P02 | [The Mom Test](https://graphite.com/blog/the-mom-test) | full_extracted_article |
| P03 | [pm-claude-skills/skills/idea-validator/SKILL.md at main · aakashg/pm-claude-skills · GitHub](https://github.com/aakashg/pm-claude-skills/blob/main/skills/idea-validator/SKILL.md) | full_extracted_file |
| P04 | [GitHub - vincent-peng/pain-point-miner: Agent Skill: Mine real user frustration signals to find product opportunities, then challenge and validate app ideas with PM scoring and App Store competitor analysis · GitHub](https://github.com/vincent-peng/pain-point-miner) | full_extracted_readme |
| P05 | [[Bug]: Cross-agent ping-pong causes excessive agent invocations, context growth, and token processing · Issue #8753 · multica-ai/multica · GitHub](https://github.com/multica-ai/multica/issues/8753) | full_extracted_issue_and_visible_comments |
| P06 | [[FEATURE] Per-subagent token visibility and step/context limits: 98% of a 2.4B-token multi-agent run was re-sent context · Issue #106025 · anthropics/claude-code · GitHub](https://github.com/anthropics/claude-code/issues/106025) | full_extracted_issue_and_visible_comments |
| P07 | [Supervisor agent does not pass context/state to sub-agent/tool (handoff missing state, only tool_call with empty args) · Issue #205 · langchain-ai/langgraph-supervisor-py · GitHub](https://github.com/langchain-ai/langgraph-supervisor-py/issues/205) | full_extracted_issue_and_visible_comments |
| P08 | [How much do multi-agent systems cost? Agent communication is burning through our token budget : r/AI_Agents](https://www.reddit.com/r/AI_Agents/comments/1w9u6us/how_much_do_multiagent_systems_cost_agent) | full_extracted_main_and_visible_comments |
| P09 | [Reddit - The heart of the internet](https://www.reddit.com/r/LangChain/comments/1thl1m3/we_tested_singleagent_vs_multiagent_on_a_real) | full_extracted_main |
| P10 | [I work on Claude Code. You've got the basic mechanism right, but to be super cle... ／ Hacker News](https://news.ycombinator.com/item?id=50284699) | full_extracted_visible_discussion |
| P11 | [GitHub - Entelligentsia/tokbench: Independent eval of token-saving middleware (lean-ctx, rtk, headroom) on a real agentic SDLC workload — reproducible bench, raw transcripts, pre-registered protocol · GitHub](https://github.com/Entelligentsia/tokbench) | full_extracted_readme |
| P12 | [GitHub - ContextDelta/context-delta-engine: Local-first context packets for AI coding agents. Delta-aware VS Code and MCP middleware that shows exactly what context is sent and why. · GitHub](https://github.com/ContextDelta/context-delta-engine) | full_extracted_readme |
| P13 | [GitHub - Archway-AI/context-relay: Evidence-preserving context compression CLI for agent workflows. · GitHub](https://github.com/Archway-AI/context-relay) | full_extracted_readme |
| P14 | [GitHub - reaatech/agent-handoff-protocol: Transfer conversations between agents mid-session. Handoff triggers, context packaging, history compression, routing, acceptance confirmation. Works over MCP and A2A. · GitHub](https://github.com/reaatech/agent-handoff-protocol) | full_extracted_readme |
| P15 | [GitHub - mksglu/context-mode: Free, local plugin that keeps tool output out of your coding agent's context window. Sandbox and SQLite FTS5 search, 99% fewer bytes in context. Works with Claude Code, Codex, Pi, OMP, OpenCode, Gemini CLI, Copilot CLI and 4 more agents. Zero telemetry. · GitHub](https://github.com/mksglu/context-mode) | search_excerpt_only |
| P16 | [GitHub - headroomlabs-ai/headroom: Compress tool outputs, logs, files, and RAG chunks before they reach the LLM. 60-95% fewer tokens, same answers. Library, proxy, MCP server. · GitHub](https://github.com/headroomlabs-ai/headroom) | search_excerpt_only |
| P17 | [GitHub - atlassian-labs/mcp-compressor: An MCP server wrapper for reducing tokens consumed by MCP tools, available in typescript, python, and rust · GitHub](https://github.com/atlassian-labs/mcp-compressor) | search_excerpt_only |
| P18 | [GitHub - rtk-ai/rtk: CLI proxy that reduces LLM token consumption by 60-90% on common dev commands. Single Rust binary, zero dependencies · GitHub](https://github.com/rtk-ai/rtk) | search_excerpt_only |
| P19 | [Langfuse joins ClickHouse](https://langfuse.com/blog/joining-clickhouse) | full_extracted_article |
| P20 | [Anthropic acquires Bun as Claude Code hits $1B \ Anthropic](https://www.anthropic.com/news/anthropic-acquires-bun-as-claude-code-reaches-usd1b-milestone) | full_extracted_article |
| P21 | [OpenAI to acquire Astral ／ OpenAI](https://openai.com/index/openai-to-acquire-astral) | full_extracted_article |
| P22 | [Building the future of software development with Cursor](https://graphite.com/blog/graphite-joins-cursor) | full_extracted_article |
| P23 | [Graphite is joining Cursor · Cursor](https://cursor.com/blog/graphite) | full_extracted_article |
| P24 | [[Bug] Native child agents run unbounded, full-context autonomous loops with no per-lineage budget → runaway token cost · Issue #3149 · Yeachan-Heo/oh-my-codex · GitHub](https://github.com/Yeachan-Heo/oh-my-codex/issues/3149) | search_excerpt_only |
| P25 | [Parallel subagents cause extreme token amplification and repeated compaction · Issue #33196 · openai/codex · GitHub](https://github.com/openai/codex/issues/33196) | search_excerpt_only |
| P26 | [[BUG]  Subagent context is re-transmitted and re-billed after rate-limit interruption; parallel subagents duplicate identical document loads · Issue #104543 · anthropics/claude-code · GitHub](https://github.com/anthropics/claude-code/issues/104543) | search_excerpt_only |
| P27 | [Maximizing the value of your Claude Code sessions ／ Hacker News](https://news.ycombinator.com/item?id=49300800) | search_excerpt_only |
| P28 | [After eight months of running a multi agent setup, the thing that actually mattered was the message bus, not the agents : r/AI_Agents](https://www.reddit.com/r/AI_Agents/comments/1vt8088/after_eight_months_of_running_a_multi_agent_setup) | search_excerpt_only |
| P29 | [I burned millions of tokens on multi-agent orchestration last ...](https://www.reddit.com/r/ClaudeAI/comments/1uqwe2s/i_burned_millions_of_tokens_on_multiagent) | search_excerpt_only |
| P30 | [How To Start A Dev Tools Company  : YC Startup Library ／ Y Combinator](https://www.ycombinator.com/library/Lu-how-to-start-a-dev-tools-company) | search_excerpt_only |

## 原厂工程、热榜入口与技术补读

| ID | 来源 | 实际阅读范围 |
| --- | --- | --- |
| R01 | [How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system) | full_extracted_article |
| R02 | [Code execution with MCP: Building more efficient agents](https://www.anthropic.com/research/code-execution-with-mcp) | full_extracted_article |
| R03 | [Towards a science of scaling agent systems: When and why agent systems work](https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/) | full_extracted_official_blog_not_linked_paper |
| R04 | [Dynamo v1.0.0 Agents](https://docs.dynamo.nvidia.com/dynamo/v1.0.0/user-guides/agents) | full_extracted_document_body |
| R05 | [before-you-build-skill](https://github.com/bin1874/before-you-build-skill/blob/main/SKILL.md) | full_file_as_research_material |
| R06 | [ProtocolBench / ProtocolRouter](https://proceedings.mlr.press/v306/du26l.html) | full_abstract_landing_page_not_paper |
| R07 | [HyLaT](https://aclanthology.org/2026.emnlp-main.181/) | official_abstract_and_search_excerpt |
| R08 | [GitHub Trending page snapshot](https://github.com/trending) | returned_page_entries_inspected |
| R09 | [CLI-Anything README](https://github.com/HKUDS/CLI-Anything/blob/main/README.md) | opening_positioning_quickstart_and_install_sections_18000_chars_of_80551 |
| R10 | [OpenSRE README](https://github.com/Tracer-Cloud/opensre/blob/main/README.md) | full_readme_22399_chars |
| D01 | [tiktoken core.py decode and decode_bytes](https://github.com/openai/tiktoken/blob/main/tiktoken/core.py) | decode_methods_and_related_comments |
| D02 | [Transformers v4.57.1 Chat templates](https://huggingface.co/docs/transformers/v4.57.1/chat_templating) | role_templates_special_tokens_continuation_sections |
| D03 | [Transformers v4.57.1 Caching](https://huggingface.co/docs/transformers/v4.57.1/cache_explanation) | mask_cache_position_generation_loop_and_layout_sections |

## 事实与设计分离

本项目的模块划分、默认16个执行票据、最多2次定向补齐加1次完整回退、20%候选成本目标、非劣界和工作包顺序均为工程或实验设计，不是来源证明的最佳参数。来源仅支持原有能力、受限研究结论或已报告问题。

## 访问与复现限制

GitHub、Exa、Firecrawl、Parallel Search/Fetch 与网页检索共同用于发现和核对。Parallel 的付费长时研究接口出现账户/API key要求，本任务没有启动该付费作业；仍完成了可用搜索与全文获取。未运行来源仓库中的模型实验，未调用真实模型API，不把公开issue的报数当作供应商账单。仓库星数是检索时快照，不是长期热度或产品质量指标。
