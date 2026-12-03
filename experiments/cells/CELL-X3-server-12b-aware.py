# Cell X3 - START THE SERVER. 12B-aware, corrected for the shape mismatch.
#
# WHAT THE 12B ACTUALLY FAILS ON (real log, 2026-10-21):
#
#   Resolved architecture: TransformersMultiModalForCausalLM
#   WARNING ... has no vLLM implementation, falling back to Transformers implementation
#   ValueError: Expected hidden_size to be 3840, but found: 256
#
# 3840 is the language model hidden size; 256 is the vision encoder's. The checkpoint
# config declares the multimodal wrapper, so vLLM wires the vision tower into the LM
# path and the shapes collide. README 3.1 says the scorer avoids this with:
#
#   --hf-overrides '{"architectures": ["Gemma4ForCausalLM"], "model_type": "gemma4"}'
#
# VllmConfig has no hf_overrides field, but it does have extra_args - that is the route.
#
# ATTEMPT LOG (so this is not re-learned):",
#   1  limit_mm_per_prompt as a dict  -> argparse exit 2, json.loads cannot parse it",
#   2  the fix here                   -> --hf-overrides only, nothing invented",
#",
# Cell 46 is still correct for the 31B. Use this cell only when the tree is on a 12B.
import dataclasses
import json
import pathlib

import litellm
import torch
from adk_submission import VllmConfig, VllmServer, discover_adapters
from adk_submission.discovery import discover_declared_models
from swegemma.config import ALLOWED_ADAPTER_EXTENSIONS

litellm.drop_params = True
INFERENCE_API_KEY = 'EMPTY'
TWELVE_B = 'gemma-4-12b-it-qat-w4a16-ct'
OVERRIDES = json.dumps({'architectures': ['Gemma4ForCausalLM'], 'model_type': 'gemma4'})


def _normalize(name):
    for prefix in ('openai/', 'google/', 'hosted_vllm/', 'custom/'):
        if name.startswith(prefix):
            return name[len(prefix):]
    return name


def field_types(cls):
    try:
        return {f.name: f.type for f in dataclasses.fields(cls)}
    except Exception:
        return {}


AGENT_DIR = pathlib.Path('/kaggle/working/submission')
assert AGENT_DIR.is_dir(), 'no submission - run Cell 44e'

declared_models = sorted({_normalize(m) for m in discover_declared_models(AGENT_DIR)})
print('declared_models', declared_models)
assert len(declared_models) == 1, 'single-model rule: %s' % declared_models
TARGET_MODEL_NAME = declared_models[0]
is_12b = TARGET_MODEL_NAME == TWELVE_B
print('target model   ', TARGET_MODEL_NAME, '(12B)' if is_12b else '(31B)')

adapters = discover_adapters(str(AGENT_DIR),
                             adapter_extensions=ALLOWED_ADAPTER_EXTENSIONS)
print('adapters       ', adapters)

gpu_count = torch.cuda.device_count()
tp_size = 4 if gpu_count >= 4 else (2 if gpu_count >= 2 else 1)

kwargs = dict(
    model=str(MODEL_PATH),
    port=8000,
    host='127.0.0.1',
    tool_call_parser='gemma4',
    reasoning_parser='gemma4',
    default_chat_template_kwargs={'enable_thinking': True},
    max_model_len=32768,
    dtype='bfloat16' if torch.cuda.is_bf16_supported() else 'auto',
    gpu_memory_utilization=0.90,
    enable_auto_tool_choice=True,
    enable_lora=True,
    max_loras=8,
    max_lora_rank=128,
    tensor_parallel_size=tp_size,
    startup_timeout=60 * 20,
)

if is_12b:
    types = field_types(VllmConfig)
    print()
    print('12B needs the text-only override:', OVERRIDES)
    print('extra_args declared as:', types.get('extra_args', 'unknown'))
    if 'extra_args' in types:
        # a list of vLLM CLI arguments is the natural shape
        kwargs['extra_args'] = ['--hf-overrides', OVERRIDES]
        print('passing extra_args =', kwargs['extra_args'])
    else:
        print('WARNING: VllmConfig has no extra_args either. The 12B cannot be served')
        print('  locally with this library version. Measure the 31B instead.')
    # DO NOT set limit_mm_per_prompt. It is a vLLM CLI argument parsed with json.loads,
    # so a dict reaches argparse as a dict repr and the server exits with code 2:
    #   argument --limit-mm-per-prompt: Value {'image': 0, ...} cannot be converted
    #   to <function loads>. It was never the documented fix either - --hf-overrides is.
    # If the shape error ever returns, the next lever is the CLI flag:
    #   kwargs['extra_args'] = ['--hf-overrides', OVERRIDES, '--language-model-only']
    # which skips the vision tower outright.

print()
print('starting vLLM: %s tp=%d' % (pathlib.Path(str(MODEL_PATH)).name, tp_size))
try:
    vllm_cfg = VllmConfig(**kwargs)
except TypeError as error:
    print()
    print('VllmConfig rejected the extra keyword(s):', error)
    print('  retrying without them - serve the 31B instead if this also fails')
    kwargs.pop('extra_args', None)
    vllm_cfg = VllmConfig(**kwargs)

server_instance = VllmServer(vllm_cfg, adapter_manifest=adapters)
server_instance.start()
print('vLLM server started on', server_instance.base_url)
models = server_instance.create_model_registry(
    aliases=[TARGET_MODEL_NAME],
    model_prefix='openai/',
    api_key=INFERENCE_API_KEY,
)
print('registry bound to', TARGET_MODEL_NAME)