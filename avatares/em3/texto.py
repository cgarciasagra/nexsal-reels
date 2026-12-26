"""Paso 1 (proceso aparte): codifica el texto fijo con T5 y guarda los vectores.
Así el modelo de texto (11 GB) no queda ocupando memoria durante la generación del video."""
import sys, os, gc, torch
sys.path.insert(0, "/content/echomimic_v3")
from omegaconf import OmegaConf
from transformers import AutoTokenizer
from accelerate import init_empty_weights
from src.wan_text_encoder import WanT5EncoderModel

modelo, salida = sys.argv[1], sys.argv[2]
prompt = sys.argv[3]
negativo = sys.argv[4]
cfg = OmegaConf.load("/content/echomimic_v3/config/config.yaml")
tk = cfg["text_encoder_kwargs"]
tok = AutoTokenizer.from_pretrained(os.path.join(modelo, tk.get("tokenizer_subpath", "tokenizer")))
with init_empty_weights():
    te = WanT5EncoderModel(**{k: v for k, v in OmegaConf.to_container(tk).items()
                              if k in WanT5EncoderModel.__init__.__code__.co_varnames})
sd = torch.load(os.path.join(modelo, tk.get("text_encoder_subpath")), map_location="cpu", mmap=True, weights_only=False)
dev = "cuda"
sd = {k: v.to(dev, torch.bfloat16) for k, v in sd.items()}  # va directo a la GPU, sin llenar la RAM
m, u = te.load_state_dict(sd, strict=False, assign=True)
print("T5 cargado · faltan", len(m), "· sobran", len(u))
te = te.to(dev).eval()

def codificar(t):
    x = tok([t], padding="max_length", max_length=512, truncation=True, add_special_tokens=True, return_tensors="pt")
    n = int(x.attention_mask.gt(0).sum())
    with torch.no_grad():
        e = te(x.input_ids.to(dev), attention_mask=x.attention_mask.to(dev))[0]
    e = e[0, :n].float()
    assert torch.isfinite(e).all(), "vectores con NaN"
    return e.cpu()

torch.save({"pos": [codificar(prompt)], "neg": [codificar(negativo)]}, salida)
print("✅ Texto codificado →", salida)
