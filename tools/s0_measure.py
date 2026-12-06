#!/usr/bin/env python3
"""Symbiote S0: install check and measurement for Ollama. Standard library only.

Put this file in the Symbiote folder and run:

    python tools/s0_measure.py              check Ollama, pull qwen3:4b + nomic-embed-text, measure, write s0_results.json
    python tools/s0_measure.py --no-pull    skip pulling (models already there)
    python tools/s0_measure.py --8b         also try qwen3:8b once (S0 asks for this)
    python tools/s0_measure.py --model NAME test another model instead of qwen3:4b
    python tools/s0_measure.py --words N    notes length for the real test (default 1200)

Pass line (design N-2, N-3): answer under 30 s and model memory under 10 GB.
"""
import sys, json, time, subprocess, urllib.request, urllib.error, shutil

HOST = 'http://127.0.0.1:11434'
BRAIN, EMBED, BIG = 'qwen3:4b', 'nomic-embed-text', 'qwen3:8b'
PROMPT = 'In two sentences, explain what a folder is to someone who has never used a computer.'
SAMPLES = ['The Romberg test checks balance with the eyes closed.',
           'Heat decays with a time constant of fourteen days.',
           'A zip file is an archive that holds other files.',
           'Open loops are tasks, dates, questions and promises left hanging.'] * 8


def arg_value(args, flag, default=None):
    """Value after a flag like --model NAME. Stops with a message if the value is missing."""
    if flag in args:
        i = args.index(flag)
        if i + 1 >= len(args) or args[i + 1].startswith('--'):
            print(f'{flag} needs a value, for example {flag} qwen3:4b-instruct-2507-q4_K_M')
            sys.exit(2)
        return args[i + 1]
    return default


def call(path, body=None, timeout=600):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode() or '{}')


def alive():
    try:
        call('/api/version', timeout=4)
        return True
    except Exception:
        return False


def have(name):
    try:
        return any(m['name'].split(':')[0] == name.split(':')[0] and
                   (':' not in name or m['name'] == name or m['name'] == name + ':latest')
                   for m in call('/api/tags')['models'])
    except Exception:
        return False


def pull(name):
    print(f'  pulling {name} (first time can take several minutes)...')
    exe = shutil.which('ollama')
    if exe:
        return subprocess.call([exe, 'pull', name]) == 0
    req = urllib.request.Request(HOST + '/api/pull', data=json.dumps({'name': name}).encode(),
                                 headers={'Content-Type': 'application/json'})
    last = ''
    with urllib.request.urlopen(req, timeout=3600) as r:
        for line in r:
            s = json.loads(line).get('status', '')
            if s != last:
                print('   ', s)
                last = s
    return True


def loaded_memory():
    """Bytes the loaded models use, from /api/ps. Returns {name: (total, vram)}."""
    try:
        return {m['name']: (m.get('size', 0), m.get('size_vram', 0)) for m in call('/api/ps').get('models', [])}
    except Exception:
        return {}


def gb(n):
    return round(n / 1024 ** 3, 2)


LEAK_HINTS = ('the user wants', 'the user is asking', 'the user asked', 'let me think', 'i need to')


def realistic_context(words=1200):
    base = ('The Romberg test checks balance with the eyes closed and the feet together. '
            'A positive result means the person sways or falls when vision is removed. '
            'Heat in the memory decays with a time constant of fourteen days after the last open. '
            'Links between notes strengthen a little each time two notes are used together. '
            'Open loops are tasks, dates, questions and promises that were left hanging. '
            'Large downloads that nobody has opened for ninety days are reported as stale. ').split()
    out = []
    while len(out) < words:
        out.extend(base)
    return ' '.join(out[:words])


def one_generate(name, prompt, num_predict):
    t = time.time()
    r = call('/api/generate', {'model': name, 'prompt': prompt, 'stream': False, 'think': False,
                               'options': {'num_ctx': 4096, 'num_predict': num_predict, 'temperature': 0.2}})
    wall = time.time() - t
    pe, pd = r.get('prompt_eval_count', 0), r.get('prompt_eval_duration', 1) / 1e9
    ee, ed = r.get('eval_count', 0), r.get('eval_duration', 1) / 1e9
    text = r.get('response', '').strip()
    return {'seconds': round(wall, 1), 'prompt_tokens': pe, 'answer_tokens': ee,
            'prompt_tokens_per_s': round(pe / pd, 1) if pd else None,
            'answer_tokens_per_s': round(ee / ed, 1) if ed else None,
            'hit_token_cap': ee >= num_predict,
            'thinking_leaked': any(h in text.lower()[:300] for h in LEAK_HINTS),
            'reply': text}


def capabilities(name):
    try:
        return call('/api/show', {'model': name}).get('capabilities', [])
    except Exception:
        return []


def measure_brain(name, words=1200):
    # load is timed separately so the real tests show loaded speed
    t = time.time()
    call('/api/generate', {'model': name, 'prompt': 'hi', 'stream': False, 'think': False,
                           'options': {'num_predict': 1}})
    load_s = time.time() - t
    short = one_generate(name, 'In two sentences, what is a folder?', 120)
    # the real job: about 1200 words of notes, then a question, answer capped at 250 tokens
    q = ('Using only the notes above, answer in at most three sentences: '
         'how fast does heat decay and what is an open loop?')
    real = one_generate(name, realistic_context(words) + '\n\n' + q, 250)
    mem = loaded_memory().get(name, (0, 0))
    return {'model': name, 'load_seconds': round(load_s, 1), 'memory_gb': gb(mem[0]), 'on_gpu_gb': gb(mem[1]),
            'short_test': short, 'real_test': real,
            'answer_seconds': real['seconds'],
            'prompt_tokens_per_s': real['prompt_tokens_per_s'],
            'answer_tokens_per_s': real['answer_tokens_per_s'],
            'reply': real['reply']}


def measure_embed(name):
    call('/api/embed', {'model': name, 'input': 'warm up'})
    out = {}
    for dims in (768, 256):
        body = {'model': name, 'input': SAMPLES}
        if dims != 768:
            body['dimensions'] = dims
        t = time.time()
        r = call('/api/embed', body)
        dt = time.time() - t
        vec = r['embeddings'][0]
        # nomic supports shortening by truncating then re-normalising if the server ignores 'dimensions'
        out[str(dims)] = {'chunks_per_s': round(len(SAMPLES) / dt, 1), 'vector_length_returned': len(vec)}
    out['note'] = 'If 256 shows length 768, the server ignored the setting; truncate and re-normalise in code (S2b).'
    return out


def main():
    args = sys.argv[1:]
    print('Symbiote S0\n')
    if not alive():
        print('Ollama is not answering on port 11434.')
        print('  - Open the Ollama app (Windows: Start menu > Ollama), or run:  ollama serve')
        print('  - Then run this again.')
        return 1
    print('Ollama is running, version', call('/api/version').get('version'))
    brain = arg_value(args, '--model', BRAIN)
    words = int(arg_value(args, '--words', 1200))
    wanted = [brain, EMBED] + ([BIG] if '--8b' in args else [])
    if '--no-pull' not in args:
        for m in wanted:
            if have(m):
                print(f'  have {m}')
            elif not pull(m):
                print(f'Could not pull {m}.')
                return 1
    results = {'ollama_version': call('/api/version').get('version'), 'measured': time.strftime('%Y-%m-%d %H:%M')}
    caps = capabilities(brain)
    print('\nModel', brain, 'reports capabilities:', ', '.join(caps) or 'unknown')
    if 'thinking' in caps:
        print('  NOTE: this model is marked as able to think. think:false is sent, but check the reply for reasoning text.')
    print('Measuring the brain', brain, f'({words} words of notes) ...')
    results['brain'] = measure_brain(brain, words)
    results['brain']['capabilities'] = caps
    print('Measuring the embedder', EMBED, '...')
    results['embedder'] = measure_embed(EMBED)
    results['embedder_memory_gb'] = gb(loaded_memory().get(EMBED + ':latest', loaded_memory().get(EMBED, (0, 0)))[0])
    if '--8b' in args:
        print('Measuring', BIG, '(once) ...')
        results['brain_8b'] = measure_brain(BIG, words)
    b = results['brain']
    total_mem = b['memory_gb'] + results['embedder_memory_gb']
    ok_time, ok_mem = b['answer_seconds'] < 30, total_mem < 10
    results['pass'] = {'answer_under_30s': ok_time, 'memory_under_10gb': ok_mem, 'total_memory_gb': round(total_mem, 2)}
    with open('s0_results.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)
    print('\n--- Results ---')
    r = b['real_test']
    print(f"Real question ({r['prompt_tokens']} tokens of notes in, {r['answer_tokens']} tokens out): {r['seconds']} s   {'PASS' if ok_time else 'FAIL'} (target under 30)")
    print(f"  reading the notes : {r['prompt_tokens_per_s']} tokens/s")
    print(f"  writing the answer: {r['answer_tokens_per_s']} tokens/s")
    print(f"Short question      : {b['short_test']['seconds']} s")
    print(f"Memory              : {total_mem:.2f} GB brain+embedder   {'PASS' if ok_mem else 'FAIL'} (target under 10)")
    print(f"Running on          : {'GPU' if b['on_gpu_gb'] > 0.1 else 'CPU only (no GPU in use)'}")
    print(f"Embedding           : {results['embedder']['768']['chunks_per_s']} chunks/s at 768")
    if r['thinking_leaked'] or b['short_test']['thinking_leaked']:
        print('WARNING: the model is writing its thinking out loud even with thinking switched off.')
    print('\nModel said  :', r['reply'][:400])
    print('\nSaved s0_results.json. Send it back and we record it in WORKLOG.md.')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except urllib.error.URLError as e:
        print('Network error talking to Ollama:', e)
        sys.exit(1)
