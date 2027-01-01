"""The painted place without its people. python empty.py PRIVATE OUT NAME...   FLUX.2 klein 4B (Apache-2.0, open weights), on the processor alone."""
import sys, os, gc, time, shutil, glob, torch
from PIL import Image
P, O, N = sys.argv[1], sys.argv[2], sys.argv[3:]; os.makedirs(O, exist_ok=True); torch.set_num_threads(os.cpu_count()); T = time.time(); I = 'black-forest-labs/FLUX.2-klein-4B'; D = torch.bfloat16
from diffusers import Flux2KleinPipeline as K
say = lambda *a: print(round(time.time() - T), 's', *a, flush=True)
ask = ['Remove all people and all birds from this illustration. Show the same place completely empty, seen by the same camera. The dock planks, posts, ropes, water, waves, buildings, hills, sky, clouds and light stay exactly as they are, in the same drawing style. Nobody is there.' + os.environ.get('MORE', '')]
p = K.from_pretrained(I, transformer=None, vae=None, torch_dtype=D); say('reader loaded')
with torch.no_grad(): e = p.encode_prompt(prompt=ask, device='cpu')[0].clone()
del p; gc.collect(); say('words read', tuple(e.shape))
for d in glob.glob(os.path.expanduser('~/.cache/huggingface/hub/models--black-forest-labs*/snapshots/*/text_encoder')):
    for f in glob.glob(d + '/*.safetensors'): r = os.path.realpath(f); os.remove(f); os.path.exists(r) and os.remove(r)
p = K.from_pretrained(I, text_encoder=None, tokenizer=None, torch_dtype=D); p.set_progress_bar_config(disable=True); say('painter loaded')
for seed in range(1, 1 + int(os.environ.get('SEEDS', 3))):
    for n in N:
        if time.time() - T > 3300: break
        t = time.time(); im = Image.open(f'{P}/{n}.png').convert('RGB').resize((1280, 720), Image.LANCZOS)
        with torch.no_grad(): r = p(image=im, prompt_embeds=e, height=720, width=1280, num_inference_steps=4, guidance_scale=1.0, generator=torch.Generator().manual_seed(seed)).images[0]
        r.save(f'{O}/{n}_{seed}.png'); say(n, seed, round(time.time() - t), 'seconds a picture')
