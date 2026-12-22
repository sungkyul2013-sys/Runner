"""Runs an open (Apache 2.0) image model on the CPU to turn layout guides into photographic textures.
usage: imagine.py MODEL_DIR JOBS.json OUT_DIR      job: {id, prompt, w, h, seed, steps, refs: [png], tile: "xy" | "x" | ""}
Prompts are encoded first by a child process so that the two halves of the model never sit in memory together.
The job file is read again after every picture, so its order can be changed while this runs."""
import sys, os, json, time, hashlib, subprocess
import torch, numpy as np
from PIL import Image
M, J, O = sys.argv[1:4]; os.makedirs(O + '/emb', exist_ok=True); torch.set_num_threads(4); D = torch.bfloat16
jobs = json.load(open(J)); key = lambda s: f"{O}/emb/{hashlib.sha1(s.encode()).hexdigest()[:16]}.pt"
if len(sys.argv) > 4 and sys.argv[4] == 'encode':
    from transformers import Qwen3ForCausalLM, Qwen2TokenizerFast
    from diffusers import Flux2KleinPipeline as P
    tk = Qwen2TokenizerFast.from_pretrained(M + '/tokenizer'); te = Qwen3ForCausalLM.from_pretrained(M + '/text_encoder', dtype=D, low_cpu_mem_usage=True).eval(); te.model.layers = te.model.layers[:28]
    with torch.inference_mode():
        for s in sorted({j['prompt'] for j in jobs}):
            if not os.path.exists(key(s)): torch.save(P._get_qwen3_prompt_embeds(te, tk, s, max_sequence_length=256).clone(), key(s))
    print('encoded', flush=True); sys.exit()
left = lambda: [j for j in json.load(open(J)) if not os.path.exists(f"{O}/{j['id']}.png") and all(os.path.exists(r) for r in j.get('refs', []))]
todo = left()
if any(not os.path.exists(key(j['prompt'])) for j in todo): subprocess.run([sys.executable, __file__, M, J, O, 'encode'], check=True)
if not todo: print('nothing to do'); sys.exit()
from diffusers import Flux2Transformer2DModel, AutoencoderKLFlux2, FlowMatchEulerDiscreteScheduler, Flux2KleinPipeline as P
from diffusers.pipelines.flux2.pipeline_flux2_klein import compute_empirical_mu
t0 = time.time(); tr = Flux2Transformer2DModel.from_pretrained(M + '/transformer', torch_dtype=D, low_cpu_mem_usage=True).eval(); vae = AutoencoderKLFlux2.from_pretrained(M + '/vae', torch_dtype=D).eval().to(memory_format=torch.channels_last); sch = FlowMatchEulerDiscreteScheduler.from_pretrained(M + '/scheduler'); print('loaded', round(time.time() - t0), 's', flush=True)
bm = vae.bn.running_mean.view(1, -1, 1, 1); bs = torch.sqrt(vae.bn.running_var.view(1, -1, 1, 1) + vae.config.batch_norm_eps)
def enc(p, w, h, tile):
    a = np.asarray(Image.open(p).convert('RGB').resize((w, h), Image.LANCZOS), np.float32) / 127.5 - 1; q = 64 if tile else 0; a = np.pad(a, ((q if 'y' in tile else 0,) * 2, (q if 'x' in tile else 0,) * 2, (0, 0)), mode='wrap') if q else a
    z = vae.encode(torch.from_numpy(a.copy()).permute(2, 0, 1)[None].to(D)).latent_dist.mode(); k = q // 8
    if k: z = z[:, :, k if 'y' in tile else 0: -k if 'y' in tile else None, k if 'x' in tile else 0: -k if 'x' in tile else None]
    return (P._patchify_latents(z).float() - bm) / bs
def dec(z, tile):
    z = P._unpatchify_latents(z.float() * bs + bm); k = 8; py, px = k if 'y' in tile else 0, k if 'x' in tile else 0
    if py: z = torch.cat([z[:, :, -k:], z, z[:, :, :k]], 2)
    if px: z = torch.cat([z[:, :, :, -k:], z, z[:, :, :, :k]], 3)
    im = vae.decode(z.to(D), return_dict=False)[0].float()[0]; H, W = im.shape[1:]; im = im[:, py * 8: H - py * 8, px * 8: W - px * 8]
    return Image.fromarray(((im.clamp(-1, 1) + 1) * 127.5).round().byte().permute(1, 2, 0).numpy())
with torch.inference_mode():
    while todo:
        j = todo[0]
        if not os.path.exists(key(j['prompt'])): os.execv(sys.executable, [sys.executable] + sys.argv)
        t0 = time.time(); w, h, n, tile = j.get('w', 1024), j.get('h', 1024), j.get('steps', 4), j.get('tile', ''); g = torch.Generator().manual_seed(j.get('seed', 1)); z = torch.randn((1, 128, h // 16, w // 16), generator=g); pe = torch.load(key(j['prompt'])); ids = P._prepare_latent_ids(z); tid = P._prepare_text_ids(pe)
        refs = [enc(r, *(j.get('rs') or (w, h)), tile) for r in j.get('refs', [])]; rid = P._prepare_image_ids(refs) if refs else None; sch.set_timesteps(sigmas=np.linspace(1., 1 / n, n), mu=compute_empirical_mu(z.shape[2] * z.shape[3], n)); sg = sch.sigmas
        for i in range(n):
            dy, dx = (int(torch.randint(z.shape[2], (1,), generator=g)) if 'y' in tile else 0), (int(torch.randint(z.shape[3], (1,), generator=g)) if 'x' in tile else 0)
            if i == 0: dy = dx = 0
            r = lambda q: torch.roll(q, (dy * q.shape[2] // z.shape[2], dx * q.shape[3] // z.shape[3]), (2, 3)); x = P._pack_latents(r(z)); m = x.shape[1]; X, I = (torch.cat([x] + [P._pack_latents(r(q)) for q in refs], 1), torch.cat([ids, rid], 1)) if refs else (x, ids)
            v = tr(hidden_states=X.to(D), timestep=sg[i:i + 1], guidance=None, encoder_hidden_states=pe, txt_ids=tid, img_ids=I, return_dict=False)[0][:, :m].float(); v = v.permute(0, 2, 1).reshape(1, 128, *z.shape[2:]); v = torch.roll(v, (-dy, -dx), (2, 3)); z = z + (sg[i + 1] - sg[i]) * v
        im = dec(z, tile); im.save(f"{O}/{j['id']}.tmp.png"); os.replace(f"{O}/{j['id']}.tmp.png", f"{O}/{j['id']}.png"); print(j['id'], f'{time.time() - t0:.0f}s', flush=True); todo = left()
print('ALLDONE', flush=True)
