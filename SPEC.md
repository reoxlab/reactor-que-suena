# SPEC — reactor-que-suena (vídeo corto Reox Lab)

- **Publicación:** lunes 17 de mayo de 2027, 13:00 (Semana de sonidos) CST, 5 redes
  (Facebook en la Página «Reox Lab», Instagram, Threads, YouTube, X) +
  TikTok en tanda posterior. Aprobado por Francisco el 2026-12-15.
- **Fuente interna:** reel thel.ab67 DebxdxQCO6O (fusión de un reactor
  nuclear sonificada). Sin leyenda de crédito en vídeo ni textos.

## Concepto

Cómo suena la fusión de un reactor: cada lectura es una función que se
escucha. Flujo de neutrones como exponencial, vida media como octavas
que caen, contador Geiger como clics de Poisson, alarma como onda
cuadrada. Sin muestras: todo sintetizado por código.

## Simulación (Python en Magi)

- Modelo de cinética puntual simplificado y declarado como tal:
  potencia exponencial con periodo de duplicación medido en la
  simulación, decaimiento radiactivo, proceso de Poisson para el
  Geiger con tasa proporcional a la potencia.
- Cifras medidas: periodo de duplicación, clics por segundo al inicio
  y al final, tiempo a la alarma. Nada copiado del reel.
- Panel de lecturas llenando el 9:16, gráficas en sincronía con el
  sonido.

## Formato (esqueleto maestro §2.3)

- 45,0 s, 1080×1920, 30 fps, español, unidades SI. Logo v2 en cabecera;
  pastilla «Simulado con Python». La construcción sonora sustituye al
  tema musical, declarado en el informe.
- Gancho con promesa, bucle abierto antes de la alarma, fragmento de
  código fijo 1–6 líneas a mitad.
- Una cifra por plano; tarjeta de suscripción solo al final.
- Toda función comentada en español.

## Repos y verificación

- Gitea privado fpena/reactor-que-suena + GitHub público
  reoxlab/reactor-que-suena, rama dev.
- Verificación completa antes de programar; FB/YT/X se programan 28
  días antes (23 abr 2027 19:00/19:15), FB siempre Página «Reox Lab»,
  YT @reoxlab, X ≤280 caracteres.
