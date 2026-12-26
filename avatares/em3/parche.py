"""Paso 2: arma /content/echomimic_v3/correr_nx.py a partir de infer_flash.py, adaptado a la T4 gratis:
- usa los vectores de texto ya calculados (sin cargar el T5 de 11 GB),
- todo en float16 (la T4 no tiene bfloat16 rápido)."""
import re
src = open("/content/echomimic_v3/infer_flash.py", encoding="utf-8").read()
src = src.replace("import decord\n", "")
ini = src.index("    # Get Text encoder")
fin = src.index("    text_encoder = text_encoder.eval()") + len("    text_encoder = text_encoder.eval()")
src = src[:ini] + '''    # Texto ya codificado (texto.py)
    _EMB = torch.load(os.environ["NX_EMB"], map_location="cpu")
    class _TextoFijo(torch.nn.Module):
        def __init__(self, dt):
            super().__init__(); self.p = torch.nn.Parameter(torch.zeros(1, dtype=dt), requires_grad=False)
        @property
        def dtype(self): return self.p.dtype
        @property
        def device(self): return self.p.device
    text_encoder = _TextoFijo(weight_dtype)''' + src[fin:]
src = src.replace("        sample = pipeline(\n            prompt, \n",
    "        sample = pipeline(\n            prompt, \n"
    "            prompt_embeds=[e.to(device, weight_dtype) for e in _EMB['pos']],\n"
    "            negative_prompt_embeds=[e.to(device, weight_dtype) for e in _EMB['neg']],\n")
s1 = '        print(f"missing keys: {len(m)}, unexpected keys: {len(u)}")\n'
src = src.replace(s1, s1 + "        del state_dict; import gc; gc.collect()\n", 1)
# menos RAM (Colab gratis tiene ~12 GB): el modelo va a la GPU apenas se carga
src = src.replace("            state_dict = load_file(transformer_path)",
    "            state_dict = load_file(transformer_path, device='cuda')", 1)
src = src.replace("        m, u = transformer.load_state_dict(state_dict, strict=False)\n",
    "        m, u = transformer.load_state_dict(state_dict, strict=False, assign=True)\n"
    "        transformer = transformer.to('cuda', weight_dtype)\n"
    "        print('parametros sin datos:', [n for n, p in transformer.named_parameters() if p.is_meta][:5])\n", 1)
src = src.replace("    clip_image_encoder = clip_image_encoder.eval()",
    "    clip_image_encoder = clip_image_encoder.to('cuda').eval(); import gc; gc.collect(); torch.cuda.empty_cache()", 1)
# torch.load sin cargar todo en RAM, y CLIP armado directo en float16
src = src.replace("import torch\n", "import torch\n_tl = torch.load\ntorch.load = lambda *a, **k: _tl(*a, **{'mmap': True, 'weights_only': False, **k})\n", 1)
src = src.replace("    clip_image_encoder = CLIPModel.from_pretrained(", "    torch.set_default_dtype(torch.float16)\n    clip_image_encoder = CLIPModel.from_pretrained(", 1)
src = src.replace("clip_image_encoder.to('cuda').eval();", "clip_image_encoder.to('cuda').eval(); torch.set_default_dtype(torch.float32);", 1)
src = src.replace("    pipeline.to(device=device)\n", "    pipeline.to(device=device)\n    pipeline.check_inputs = lambda *a, **k: None\n", 1)
assert "check_inputs = lambda" in src
assert "set_default_dtype(torch.float32)" in src and "_tl(*a" in src
assert "assign=True)" in src and "device='cuda')" in src and "clip_image_encoder.to('cuda')" in src
assert "_EMB['neg']" in src and "_TextoFijo" in src
open("/content/echomimic_v3/correr_nx.py", "w", encoding="utf-8").write(src)
print("✅ correr_nx.py listo")
