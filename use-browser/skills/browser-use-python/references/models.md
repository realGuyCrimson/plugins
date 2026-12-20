# LLM providers

Every class is importable from `browser_use` (except `ChatLiteLLM`). Most accept any model
string the provider serves; check the provider's model list rather than assuming. Put keys in
`.env` and call `load_dotenv()`.

| Provider | Class | Key / config |
|---|---|---|
| OpenAI | `ChatOpenAI(model='gpt-4.1-mini')` | `OPENAI_API_KEY`; `base_url=` for compatible APIs |
| Anthropic | `ChatAnthropic(model='claude-sonnet-4-6', temperature=0.0)` | `ANTHROPIC_API_KEY` |
| Google Gemini | `ChatGoogle(model='gemini-2.5-flash')` | `GOOGLE_API_KEY`; `vertexai=True` for Vertex AI |
| Azure OpenAI | `ChatAzureOpenAI(model='gpt-4.1-mini')` | `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY` (or `_KEY`), optional `AZURE_OPENAI_DEPLOYMENT` |
| AWS Bedrock | `ChatAWSBedrock(model=..., aws_region='us-east-1')`, `ChatAnthropicBedrock(...)` | AWS credential chain, profiles, IAM, `aws_sso_auth=True`; extra `[aws]` |
| DeepSeek | `ChatDeepSeek(model='deepseek-v4-flash')` | `DEEPSEEK_API_KEY` |
| Mistral | `ChatMistral(model='mistral-medium-latest')` | `MISTRAL_API_KEY` |
| Groq | `ChatGroq(model='meta-llama/llama-4-maverick-17b-128e-instruct')` | `GROQ_API_KEY` |
| Cerebras | `ChatCerebras(model='gpt-oss-120b')` | `CEREBRAS_API_KEY` |
| Ollama (local) | `ChatOllama(model='llama3.1:8b', ollama_options={'num_ctx': 32000})` | `ollama serve`; `host=` for a remote server |
| OpenRouter | `ChatOpenRouter(model='anthropic/claude-sonnet-4-6')` | `OPENROUTER_API_KEY` |
| OrcaRouter | `ChatOrcaRouter(model=...)` | `ORCAROUTER_API_KEY` |
| Vercel AI Gateway | `ChatVercel(model='anthropic/claude-sonnet-4-6', provider_options={'gateway': {'order': ['vertex', 'anthropic']}})` | `AI_GATEWAY_API_KEY` or `VERCEL_OIDC_TOKEN` |
| Oracle OCI | `ChatOCIRaw(model_id=..., service_endpoint=..., compartment_id=..., provider='meta')` | `~/.oci/config`; `auth_type` `API_KEY` / `INSTANCE_PRINCIPAL` / `RESOURCE_PRINCIPAL`; extra `[oci]` |
| LiteLLM | `from browser_use.llm.litellm import ChatLiteLLM`; `ChatLiteLLM(model='openai/gpt-5')` | `uv pip install litellm`; provider keys as LiteLLM expects |

Without `llm=`, `Agent` reads `DEFAULT_LLM` in `provider_model` form with underscores
(`openai_gpt_4o`, `azure_gpt_4_1_mini`, `google_gemini_2_5_flash`, `mistral_large`), keys from
the environment.

## Notes by provider

- **Anthropic:** coordinate clicking turns on automatically for `claude-sonnet-4-*` and
  `claude-opus-4-*`; Sonnet screenshots are resized to 1400x850 for the model.
- **Gemini:** `GEMINI_API_KEY` is the old name; use `GOOGLE_API_KEY`.
- **Azure:** models that only speak the Responses API (`gpt-5.1-codex*`, `gpt-5-codex`,
  `codex-mini-latest`, `computer-use-preview`) are detected automatically
  (`use_responses_api='auto'`; force with `True`/`False`). They need
  `api_version='2025-03-01-preview'` or newer.
- **Ollama:** the default context window is often too small for browser state; raise
  `num_ctx`.
- **Small or unusual models** may emit malformed actions (`[{"navigate": "x.com"}]` instead of
  `[{"navigate": {"url": "x.com"}}]`). Add a correct example to `extend_system_message`, or
  use `flash_mode=True`. Text-only models need `use_vision=False`.

## OpenAI-compatible endpoints

```python
ChatOpenAI(model='qwen-vl-max', base_url='https://dashscope-intl.aliyuncs.com/compatible-mode/v1', api_key=os.environ['ALIBABA_CLOUD'])
ChatOpenAI(model='Qwen/Qwen2.5-VL-72B-Instruct', base_url='https://api-inference.modelscope.cn/v1', api_key=os.environ['MODELSCOPE_API_KEY'])
ChatOpenAI(model='deepseek/deepseek-r1', base_url='https://api.novita.ai/v3/openai', api_key=os.environ['NOVITA_API_KEY'])
```

Use the `/v1` base URL, not `/v1/chat/completions`. Of the Qwen family only `qwen-vl-max`
handles the action schema reliably.

## Self-hosted open-weights browser model

`browser-use/bu-30b-a3b-preview` (30B total, 3B active, 64K context) runs on your own GPU and
gets simplified prompts and coordinate clicking automatically:

```bash
vllm serve browser-use/bu-30b-a3b-preview --max-model-len 65536 --host 0.0.0.0 --port 8000
```

```python
llm = ChatOpenAI(model='browser-use/bu-30b-a3b-preview', base_url='http://localhost:8000/v1', api_key='not-needed')
```

## Choosing

Use what the user already pays for. Larger frontier models do best on long, messy tasks;
fast models (Groq, Gemini Flash Lite) with `flash_mode=True` suit short scripted ones. A
cheap `page_extraction_llm` cuts the cost of `extract`, and `fallback_llm` keeps runs alive
through provider outages.
