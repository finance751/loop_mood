"""python3 tools/voice.py <сводка.json> <сводка-с-голосом.json>
Записывает сводку голосом Ра (Piper, голос denis, CC0) и кладёт записи в поле audio. Бесплатно, без ключей. Оба файла держать вне репозитория."""
import sys, json, datetime, base64, hashlib, os, subprocess, tarfile, tempfile, urllib.request, wave
URL = 'https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-ru_RU-denis-medium.tar.bz2'
SHA = 'efa4c18e0b5e32b81d1b6df36b9d312831e5d545200e27848ef926a4cd930300'
CACHE = os.path.expanduser('~/.cache/loopmood-voice')
DAY = 'первое второе третье четвёртое пятое шестое седьмое восьмое девятое десятое одиннадцатое двенадцатое тринадцатое четырнадцатое пятнадцатое шестнадцатое семнадцатое восемнадцатое девятнадцатое двадцатое'.split()
DAY += ['двадцать ' + d for d in DAY[:9]] + ['тридцатое', 'тридцать первое']
MON = 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()
WDAY = 'понедельник вторник среду четверг пятницу субботу воскресенье'.split()

def model():
    path = os.path.join(CACHE, 'vits-piper-ru_RU-denis-medium', 'ru_RU-denis-medium.onnx')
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
        if s.get('say'): out['3:' + k] = f"Прогноз на {WDAY[datetime.date.fromisoformat(k).weekday()]}. " + s['say'] + ' ' + end
    return {k: ' '.join(t.split()) for k, t in out.items()}

def main(src, dst):
    d = json.load(open(src, encoding='utf-8'))
    try: from piper_tts import PiperVoice, SynthesisConfig
    except ImportError: from piper import PiperVoice, SynthesisConfig
    voice = PiperVoice.load(model()); audio = {}; k = .93
    with tempfile.TemporaryDirectory() as t:
        for key, text in lines(d).items():
            w, m = os.path.join(t, 'a.wav'), os.path.join(t, 'a.mp3')
            with wave.open(w, 'wb') as f: voice.synthesize_wav(text, f, syn_config=SynthesisConfig(length_scale=1.1, noise_scale=.6))
            with wave.open(w) as f: rate = f.getframerate()
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', w, '-af', f'asetrate={int(rate * k)},aresample={rate},atempo={1 / k:.4f},bass=g=4:f=120,acompressor=threshold=-18dB:ratio=2.5,loudnorm=I=-16:TP=-1.5,aresample={rate}', '-ac', '1', '-b:a', '32k', m], check=True)
            b = open(m, 'rb').read(); audio[key] = base64.b64encode(b).decode()
            print(key, f'{len(b) * 8 / 32000:.1f} с', text)
    d['audio'] = audio
    json.dump(d, open(dst, 'w', encoding='utf-8'), ensure_ascii=False)

if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
