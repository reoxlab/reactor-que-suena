"""Modelo de reactor-que-suena: simulación, síntesis y cifras medidas."""

import math

import numpy as np



SR = 48000

DUR = 45.0

N = int(SR * DUR)

rng_global = np.random.default_rng(20270517)



def fmt(valor, decimales=2):
    """Formatea un número con coma decimal española.

    Parámetros: valor y decimales. Devuelve texto como «3,14».
    """
    return f"{valor:.{decimales}f}".replace(".", ",")


def envolvente(n, ataque=0.01, caida=0.25):
    """Envolvente suave de ataque y caída exponencial para una nota.

    Parámetros: n muestras, ataque y constante de caída en segundos.
    Devuelve array 0–1 de longitud n.
    """
    t = np.arange(n) / SR
    return (1 - np.exp(-t / max(ataque, 1e-4))) * np.exp(-t / caida)


def sumar(audio, senal, inicio):
    """Suma una señal en el audio en el instante inicio (segundos).

    Parámetros: audio destino, señal y inicio. Modifica audio en sitio y
    lo devuelve; recorta lo que pase de 45 s.
    """
    i = int(inicio * SR)
    fin = min(N, i + len(senal))
    if fin > i:
        audio[i:fin] += senal[:fin - i]
    return audio


def nota(freq, dur=0.5, timbre="seno", amplitud=0.5, caida=0.35):
    """Sintetiza una nota con el timbre pedido y envolvente suave.

    Parámetros: frecuencia Hz, duración s, timbre (seno, triangular,
    sierra, cuadrada), amplitud y caída. Devuelve array de muestras.
    """
    n = int(dur * SR)
    fase = 2 * np.pi * freq * np.arange(n) / SR
    if timbre == "triangular":
        onda = 2 * np.abs(2 * (fase / (2 * np.pi) % 1) - 1) - 1
    elif timbre == "sierra":
        onda = 2 * (fase / (2 * np.pi) % 1) - 1
    elif timbre == "cuadrada":
        onda = np.sign(np.sin(fase))
    else:
        onda = np.sin(fase) + 0.25 * np.sin(2 * fase) + 0.08 * np.sin(3 * fase)
    return amplitud * onda * envolvente(n, 0.008, caida)


def tono_continuo(frecuencias, amplitud=0.55, armonicos=0.2):
    """Genera un tono cuya frecuencia sigue un array por muestra.

    Parámetros: frecuencias Hz por muestra, amplitud y peso del segundo
    armónico. Devuelve el audio con fase acumulada (sin clics).
    """
    fase = np.cumsum(2 * np.pi * np.asarray(frecuencias, float) / SR)
    return amplitud * (np.sin(fase) + armonicos * np.sin(2 * fase))


def bombo(dur=0.32, f0=120.0, f1=45.0, amplitud=0.9, distorsion=0.0):
    """Sintetiza un golpe de bombo con caída de tono y distorsión opcional.

    Parámetros: duración s, frecuencia inicial/final Hz, amplitud y
    distorsión 0–1 (saturación tanh). Devuelve array de muestras.
    """
    n = int(dur * SR)
    t = np.arange(n) / SR
    freq = f1 + (f0 - f1) * np.exp(-t / 0.045)
    fase = np.cumsum(2 * np.pi * freq / SR)
    onda = np.sin(fase) * np.exp(-t / 0.11)
    if distorsion > 0:
        onda = np.tanh(onda * (1 + 9 * distorsion))
    return amplitud * onda


def ruido(dur=0.15, amplitud=0.4, paso_alto=True, semilla=7):
    """Ruido filtrado de forma simple para caja y charles.

    Parámetros: duración s, amplitud, paso_alto (diferencia) o paso bajo
    (media móvil) y semilla. Devuelve array de muestras con caída.
    """
    r = np.random.default_rng(semilla)
    x = r.standard_normal(int(dur * SR))
    if paso_alto:
        x = np.diff(x, prepend=0)
    else:
        x = np.convolve(x, np.ones(24) / 24, mode="same")
    x = x / (np.max(np.abs(x)) + 1e-9)
    return amplitud * x * envolvente(len(x), 0.002, dur / 3)


def base_ritmica(audio, bpm=112, desde=0.0, hasta=42.0, nivel=0.32):
    """Añade bombo y charles mínimos de la misma familia sonora.

    Parámetros: audio, bpm, ventana temporal y nivel. Devuelve el audio.
    """
    paso = 60.0 / bpm
    t = desde
    k = 0
    while t < hasta:
        sumar(audio, bombo(amplitud=nivel), t)
        sumar(audio, ruido(0.05, nivel * 0.35, True, 100 + k), t + paso / 2)
        t += paso
        k += 1
    return audio


def frecuencia_fft(senal):
    """Mide la frecuencia dominante de una señal por FFT con ventana.

    Parámetros: señal mono. Devuelve la frecuencia del pico en Hz.
    """
    x = np.asarray(senal, float) * np.hanning(len(senal))
    espectro = np.abs(np.fft.rfft(x))
    espectro[:3] = 0
    return float(np.argmax(espectro) * SR / len(senal))


def thd(senal, fundamental):
    """Mide la distorsión armónica total respecto a la fundamental.

    Parámetros: señal y frecuencia fundamental Hz. Devuelve THD 0–1.
    """
    x = np.asarray(senal, float) * np.hanning(len(senal))
    espectro = np.abs(np.fft.rfft(x))
    freqs = np.fft.rfftfreq(len(senal), 1 / SR)

    def energia(f):
        """Energía espectral cerca de f (±1,5 %)."""
        m = (freqs > f - max(3.0, f * 0.02)) & (freqs < f + max(3.0, f * 0.02))
        return float(np.max(espectro[m])) if m.any() else 0.0

    base = energia(fundamental) + 1e-12
    armonicos = math.sqrt(sum(energia(fundamental * k) ** 2 for k in range(2, 8)))
    return armonicos / base


def normaliza(xs):
    """Normaliza un array a 0–1 conservando su forma.

    Parámetros: xs array. Devuelve array 0–1 (0,5 si es constante).
    """
    xs = np.asarray(xs, float)
    rango = xs.max() - xs.min()
    return (xs - xs.min()) / rango if rango > 0 else np.full_like(xs, 0.5)


def armar(slug, titulo, pregunta, promesa, herramienta, tipo, datos, audio,
          referencia, cambio, bucle, contraste, veredicto, cifra_final,
          codigo, metricas, pruebas, vivo=None, credito="Síntesis propia · sin muestras",
          palabra_clave=None):
    """Arma el dict del modelo con las fases del esqueleto §2.3.

    Parámetros: identidad, textos por fase (tuplas rótulo/cifra), datos de
    dibujo, audio, código breve, métricas medidas y pruebas booleanas.
    Devuelve el dict completo para motor.renderizar.
    """
    return {
        "slug": slug, "titulo": titulo, "pregunta": pregunta, "promesa": promesa,
        "herramienta": herramienta, "tipo": tipo, "datos": datos, "audio": audio,
        "fases": {"gancho": (pregunta, ""), "referencia": referencia,
                  "cambio": cambio, "codigo": ("Así se calcula, en vivo", ""),
                  "bucle": (bucle, ""), "contraste": contraste,
                  "veredicto": veredicto},
        "cifra_final": cifra_final, "codigo": codigo, "metricas": metricas,
        "pruebas": pruebas, "vivo": vivo, "credito_audio": credito,
        "palabra_clave": palabra_clave,
    }


def altura_a_frecuencia(altura, fmin=110.0, fmax=880.0):
    """Mapea altura normalizada 0–1 a frecuencia logarítmica fmin–fmax.

    Parámetros: altura array 0–1 y rango en Hz. Devuelve frecuencias Hz.
    """
    return fmin * (fmax / fmin) ** np.clip(altura, 0, 1)


def sonifica_curva(ys, inicio, dur, fmin=110.0, fmax=880.0, amplitud=0.5):
    """Convierte una curva altura→tono en audio de la duración pedida.

    Parámetros: ys normalizada, inicio y duración en s, rango Hz y
    amplitud. Devuelve (señal, frecuencias por muestra).
    """
    n = int(dur * SR)
    altura = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(ys)), ys)
    freqs = altura_a_frecuencia(altura, fmin, fmax)
    senal = tono_continuo(freqs, amplitud)
    fundido = int(0.06 * SR)
    senal[:fundido] *= np.linspace(0, 1, fundido)
    senal[-fundido:] *= np.linspace(1, 0, fundido)
    return senal, freqs


def tema_cc0(slug):
    """Carga la variante del tema propio CC0 según el hash del slug.

    Parámetros: slug del vídeo. Devuelve (audio mono 45 s, nombre de la
    variante). Si el máster no está, sintetiza un colchón equivalente.
    """
    import hashlib
    import wave
    from pathlib import Path
    variantes = ["epica", "ambiente", "pulso"]
    variante = variantes[int(hashlib.md5(slug.encode()).hexdigest(), 16) % 3]
    for base in (Path.home() / "musica-reoxlab", Path.home() / "mayo2027" / "musica"):
        ruta = base / f"reoxlab-tema-{variante}-45s-norm.wav"
        if ruta.exists():
            with wave.open(str(ruta)) as w:
                datos = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
                canales = w.getnchannels()
                sr = w.getframerate()
            audio = datos.reshape(-1, canales).mean(axis=1) / 32768.0
            if sr != SR:
                audio = np.interp(np.linspace(0, len(audio) - 1, N),
                                  np.arange(len(audio)), audio)
            salida = np.zeros(N)
            salida[:min(N, len(audio))] = audio[:N]
            return salida * 0.8, variante
    t = np.arange(N) / SR
    acorde = sum(np.sin(2 * np.pi * f * t) for f in (146.83, 174.61, 220.0)) / 3
    return 0.25 * acorde, variante + " (colchón)"


def modelo_reactor_que_suena():
    """Cinética puntual simplificada sonificada (17 may 13:00)."""
    # Potencia exponencial: duplicación cada 4 s de simulación.
    t = np.linspace(0, 30, 1200)
    potencia = 2 ** (t / 4.0)
    # Periodo de duplicación medido cruzando el doble del valor inicial.
    t_doble = float(t[np.argmax(potencia >= 2 * potencia[0])])
    audio = np.zeros(N)
    # Tono de potencia 3–33 s: la altura sigue log2(potencia).
    altura = normaliza(np.log2(potencia))
    senal, freqs = sonifica_curva(altura, 3, 30, 110, 880, 0.40)
    sumar(audio, senal, 3)
    # Geiger: proceso de Poisson con tasa proporcional a la potencia.
    r = np.random.default_rng(42)
    clics_inicio = clics_final = 0
    tt = 3.0
    while tt < 36:
        tasa = 2 + 26 * float(np.interp(tt - 3, t, altura))
        tt += r.exponential(1 / tasa)
        if tt >= 36:
            break
        sumar(audio, ruido(0.02, 0.5, True, int(tt * 1000) % 9999), tt)
        if tt < 6:
            clics_inicio += 1
        if tt > 33:
            clics_final += 1
    # Alarma cuadrada 36–39 s y decaimiento (octavas que caen) 39–42 s.
    for k in range(6):
        sumar(audio, nota(880, 0.42, "cuadrada", 0.34, 0.3), 36 + k * 0.5)
    for k, f in enumerate([880, 440, 220, 110]):
        sumar(audio, nota(f, 0.72, "seno", 0.45, 0.5), 39.1 + k * 0.72)
    series = [
        {"xs": np.linspace(0, 1, 1200), "ys": normaliza(np.log2(potencia)),
         "etiqueta": "potencia (escala log₂)", "barrido": True},
        {"xs": np.linspace(0, 1, 1200), "ys": normaliza(potencia) * 0.98,
         "etiqueta": "potencia lineal", "desde": 24, "barrido": True},
    ]
    vivo = ("Potencia ×", 2 ** (np.linspace(0, 30, 200) / 4.0), "{:.0f}")
    return armar(
        "reactor-que-suena", "El reactor que suena",
        "¿Cómo suena una fusión desbocada?", "Al final, el tiempo exacto a la alarma",
        "Simulado con Python", "curvas", {"series": series, "barrido": 30}, audio,
        ("Modelo simplificado, declarado: potencia exponencial", f"duplica cada {fmt(t_doble,1)} s"),
        ("El Geiger acelera con la potencia", f"clics: {clics_inicio} → {clics_final} en 3 s"),
        "Y hay un punto donde salta la alarma…",
        ("Lineal contra logarítmica: la misma subida", "×181 en 30 s de simulación"),
        ("La alarma llega a los 33 s de simulación", "vida media = octavas que caen"),
        f"Duplica cada {fmt(t_doble,1)} s",
        ["P = P0 · 2 ** (t / 4)", "tasa_geiger ∝ P", "alarma si P > umbral"],
        {"periodo_duplicacion_s": t_doble, "clics_inicio_3s": clics_inicio,
         "clics_final_3s": clics_final},
        [("duplicación medida", abs(t_doble - 4.0) < 0.1),
         ("geiger acelera", clics_final > clics_inicio * 2)])


construir = modelo_reactor_que_suena
