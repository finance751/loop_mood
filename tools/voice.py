"""python3 tools/voice.py <сводка.json> <сводка-с-голосом.json>
Записывает сводку голосом Ра и кладёт записи в поле audio. Оба файла держать вне репозитория.
Если в окружении есть GEMINI_API_KEY, говорит Gemini, иначе бесплатный Piper (женский голос irina, с 14.12.2026)."""
import sys, json, datetime, base64, hashlib, os, re, subprocess, tarfile, tempfile, time, urllib.error, urllib.request, wave
URL = 'https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-ru_RU-irina-medium.tar.bz2'
SHA = '1fc0f54e5e084fe287c07909f2f6e0ba6d857864cf800e3ab80286a4e8233008'
CACHE = os.path.expanduser('~/.cache/loopmood-voice')
DAY = 'первое второе третье четвёртое пятое шестое седьмое восьмое девятое десятое одиннадцатое двенадцатое тринадцатое четырнадцатое пятнадцатое шестнадцатое семнадцатое восемнадцатое девятнадцатое двадцатое'.split()
DAY += ['двадцать ' + d for d in DAY[:9]] + ['тридцатое', 'тридцать первое']
MON = 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()
WDAY = 'понедельник вторник среду четверг пятницу субботу воскресенье'.split()

def model():
    path = os.path.join(CACHE, 'vits-piper-ru_RU-irina-medium', 'ru_RU-irina-medium.onnx')
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        tar = os.path.join(CACHE, 'm.tar.bz2')
        urllib.request.urlretrieve(URL, tar)
        if hashlib.sha256(open(tar, 'rb').read()).hexdigest() != SHA: sys.exit('файл голоса не совпал с проверенным, голос не записан')
        with tarfile.open(tar) as t: t.extractall(CACHE, filter='data')
        os.remove(tar)
    return path

def lines(d):
    """Что говорит Ра на каждом кадре. Тот же порядок в docs/index.html, функция words."""
    v = d['voice']; _, m, day = map(int, v['date'].split('-'))
    end = ' '.join(v.get('tasks', [])) + ' Хорошего дня!'
    out = {'0': f"Привет, это Ра! {v.get('alert', '')} Вот главное за {DAY[day - 1]} {MON[m - 1]}. {v['f'][0]}", '1': v['f'][1], '2': v['f'][2], '3': end}
    for k, s in d.get('sky', {}).items():
        t = s.get('text') or s.get('say')  # с 14.12.2026 читаем прогноз полностью (Костя)
        if t: out['3:' + k] = f"Прогноз на {WDAY[datetime.date.fromisoformat(k).weekday()]}. " + t + ' ' + end
    return {k: ' '.join(t.split()) for k, t in out.items()}

NAMES = {'этси': '+этси', 'падел': 'п+адел', 'малу': 'мал+у', 'пилатес': 'пил+атес', 'ра': 'ра'}
def stress():
    """Ударения (silero-stress, MIT). Без них голос ошибается в словах; если модуль не поставился, читаем как есть."""
    try:
        try: from silero_stress import load_accentor
        except ImportError:
            subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--break-system-packages', 'silero-stress'], check=True, timeout=500, capture_output=True)
            from silero_stress import load_accentor
        acc = load_accentor()
    except Exception as e:
        print('ударения не расставлены:', type(e).__name__); return lambda t: t
    def word(m):
        w = m[0]; n = NAMES.get(w.replace('+', '').lower())
        if n: w = n[:1].upper() + n[1:] if w.replace('+', '')[0].isupper() and n[0] != '+' else n
        if len(re.findall('[аеёиоуыэюя]', w, re.I)) < 2: return w.replace('+', '')
        return re.sub(r'\+([аеёиоуыэюя])', lambda k: k[1] + '\u0301', w, flags=re.I)
    return lambda t: re.sub(r'[а-яё+]+', word, acc(t), flags=re.I)

def piper():
    try: from piper_tts import PiperVoice, SynthesisConfig
    except ImportError: from piper import PiperVoice, SynthesisConfig
    voice, mark, k = PiperVoice.load(model()), stress(), .93
    def make(text, w):
        with wave.open(w, 'wb') as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(voice.config.sample_rate)
            for part in re.findall(r'[^.!?]+[.!?]*', text):
                if not part.strip(): continue
                for c in voice.synthesize(mark(part.strip()), syn_config=SynthesisConfig(length_scale=1.15, noise_scale=.6, noise_w_scale=.7)): f.writeframes(c.audio_int16_bytes)
                f.writeframes(b'\0\0' * int(voice.config.sample_rate * .32))
        r = voice.config.sample_rate
        return f'asetrate={int(r * k)},aresample={r},atempo={1 / k:.4f},bass=g=3:f=120,'
    return make

def gemini(key):
    body = lambda t: json.dumps({'model': os.environ.get('GEMINI_MODEL') or 'gemini-3.8-flash-tts',
        'input': [{'type': 'user_input', 'content': [{'type': 'text', 'text': t, 'annotations': [{'type': 'speech_metadata', 'style': 'calm, deep and warm, unhurried, clear native Russian pronunciation, like a trusted advisor giving a short morning briefing'}]}]}],
        'response_format': {'type': 'audio'}, 'generation_config': {'speech_config': [{'voice': os.environ.get('GEMINI_VOICE') or 'Charon'}]}}).encode()
    def make(text, w):
        for n in range(3):
            try:
                q = urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/interactions', body(text), {'x-goog-api-key': key, 'Content-Type': 'application/json'})
                a = json.load(urllib.request.urlopen(q, timeout=120)); break
            except urllib.error.HTTPError as e:
                if n == 2 or e.code not in (429, 500, 502, 503): raise RuntimeError(f'Gemini ответил {e.code}: ' + json.loads(e.read() or b'{}').get('error', {}).get('message', '')[:200]) from None
                time.sleep(35)
        data = [c['data'] for s in a['steps'] if s.get('type') == 'model_output' for c in s['content'] if c.get('type') == 'audio'][-1]
        open(w, 'wb').write(base64.b64decode(data)); return ''
    return make

def record(d, make, keys, quiet):
    audio = {}
    with tempfile.TemporaryDirectory() as t:
        for key, text in lines(d).items():
            if keys and key not in keys: continue
            w, m = os.path.join(t, 'a.wav'), os.path.join(t, 'a.mp3')
            pre = make(text, w)
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', w, '-af', pre + 'acompressor=threshold=-18dB:ratio=2.5,loudnorm=I=-16:TP=-1.5,aresample=24000', '-ac', '1', '-b:a', '40k', m], check=True)
            b = open(m, 'rb').read(); audio[key] = base64.b64encode(b).decode()
            print(key, f'{len(b) * 8 / 40000:.1f} с', '' if quiet else text)
    return audio

def main(src, dst):
    d = json.load(open(src, encoding='utf-8')); key = os.environ.get('GEMINI_API_KEY'); quiet = bool(os.environ.get('CI')) # журнал GitHub открыт всем: тексты туда не пишем
    if key:
        nxt = str(datetime.date.fromisoformat(d['voice']['date']) + datetime.timedelta(1))
        d['audio'] = record(d, gemini(key), {'0', '1', '2', '3', '3:' + nxt}, quiet)
    else: d['audio'] = record(d, piper(), None, quiet)
    json.dump(d, open(dst, 'w', encoding='utf-8'), ensure_ascii=False)

if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
