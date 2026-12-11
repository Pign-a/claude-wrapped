<div align="center">

<img src="scripts/spark.png" width="88" alt="">

# Claude Wrapped

**Tu año con Claude Code, contado como un video vertical estilo Wrapped.**

Una skill de Claude Code que lee el historial guardado en tu computadora y arma una historia animada de 60 a 70 segundos, en español, con música y con Clawd recorriendo cada tarjeta.

[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-C6F24E?style=flat-square&labelColor=07070b)](LICENSE)
[![Skill de Claude Code](https://img.shields.io/badge/skill-Claude%20Code-C6F24E?style=flat-square&labelColor=07070b)](SKILL.md)
[![Video 1080x1920](https://img.shields.io/badge/video-1080x1920-C6F24E?style=flat-square&labelColor=07070b)](#qué-recibís)
[![Datos 100% locales](https://img.shields.io/badge/datos-100%25%20locales-C6F24E?style=flat-square&labelColor=07070b)](#privacidad)

<sub>Proyecto no oficial. No tiene relación con Anthropic ni con Spotify.</sub>

</div>

---

## Qué recibís

| | |
|---|---|
| **Video** | MP4 vertical de 1080x1920, 30 fps, de 60 a 70 segundos, listo para LinkedIn, Instagram o TikTok |
| **Miniatura** | La portada en JPG, para la vista previa del post |
| **Página** | `wrapped.html`, para ver la historia en el navegador con sonido |
| **Música** | Una pista armada con grabaciones reales de instrumentos, con un drop en la tarjeta de tokens |

Cada número sale de tus propios archivos. Nada se escribe a mano y nada sale de tu computadora.

## Las tarjetas

| Tarjeta | Qué muestra | Necesita el export |
|---|---|:---:|
| Portada | Tu año y el título | |
| Hitos del año | De 3 a 7 momentos que elegís vos | |
| Total | Prompts y sesiones | |
| Horas | Horas de trabajo con Claude Code | |
| Meses | Tu actividad mes a mes | |
| Día récord | El día con más actividad | |
| Racha | Tu racha de días seguidos | |
| Tokens | Los tokens del año | |
| Modelos | Los modelos que más usaste | |
| Lo que se construyó | Commits y repositorios | |
| Lo que hizo Claude | Las herramientas más usadas | |
| Agentes en la nube | Tus rutinas y agentes | Sí |
| Más allá del código | Chats y temas de claude.ai | Sí |
| Métodos | Skills y plugins que usaste | |
| Plugin propio | Si tenés un plugin tuyo | |
| Resumen | El cierre del año | |

Si falta el dato de una tarjeta, la tarjeta no aparece. El video se arma igual.

> [!TIP]
> **Para el mejor resultado, pedí tu export de claude.ai antes de empezar.** Suma los chats, las palabras que escribió Claude, los agentes en la nube y los temas del año. Anthropic no da un plazo fijo y en la práctica suele llegar en menos de un día, así que conviene pedirlo primero.

---

## Paso a paso

### 1. Pedí tu export de claude.ai (recomendado)

1. Entrá a [claude.ai](https://claude.ai) desde la web o desde la app de escritorio. Desde el celular no se puede.
2. Abrí **Settings > Privacy** y tocá **Export data**.
3. Esperá el mail con el enlace de descarga.

> [!IMPORTANT]
> El enlace vence a las 24 horas y puede servir para una sola descarga. Bajalo apenas llegue. Si se vence, pedí el export de nuevo.

En los planes Team y Enterprise, un owner tiene que habilitar *Allow members to export their own data* para que puedas pedirlo. Más detalles en la [guía oficial de Anthropic](https://support.claude.com/en/articles/9450526-export-your-claude-data).

### 2. Revisá los requisitos

| Necesitás | Cómo comprobarlo | Para qué |
|---|---|---|
| Python 3.10 o más nuevo | `python --version` | Las estadísticas y la página |
| numpy, scipy y soundfile | `python -c "import numpy, scipy, soundfile"` | La música. Si faltan, Claude Code los instala en un entorno aislado |
| ffmpeg en el PATH | `ffmpeg -version` | El volumen de la música y el MP4 |
| Node 18 o más nuevo | `node --version` | La captura de cuadros |
| Chrome o Edge | Se busca solo | La captura de cuadros |
| Conexión a internet | | Las tipografías Unbounded y Figtree |

En Windows usá `python`, no `python3`.

### 3. Instalá la skill

**macOS y Linux**

```bash
git clone https://github.com/Pign-a/claude-wrapped ~/.claude/skills/claude-wrapped
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/Pign-a/claude-wrapped "$HOME\.claude\skills\claude-wrapped"
```

Si no usás git, descargá el ZIP del repositorio y copiá la carpeta entera a `~/.claude/skills/claude-wrapped`. La carpeta `sounds` tiene que ir completa.

### 4. Pedíselo a Claude Code

Abrí Claude Code y escribí:

```
/claude-wrapped
```

O pedilo con tus palabras: *"armame mi Claude Wrapped"*.

Claude Code arma una carpeta de trabajo en `~/claude-wrapped-<año>`, copia los scripts y calcula tus números.

**Si tenés el export:** descomprimí cada parte del ZIP dentro de `~/claude-wrapped-<año>/export/` antes de correr las estadísticas. Claude Code te avisa en qué momento.

### 5. Elegí tu historia

Claude Code te propone los hitos del año y, con el export, de 3 a 5 temas generales. Vos ajustás el texto.

Después te muestra una tabla con cada tarjeta, el número que muestra y de dónde sale. Confirmás o sacás las que quieras.

### 6. Revisá y recibí el video

Antes del render, Claude Code saca una imagen por tarjeta y revisa que no haya textos encimados ni datos personales. Abrí `wrapped.html` y tocá **Reproducir** para verlo con sonido.

El render final tarda de 10 a 15 minutos. Al terminar recibís `wrapped.mp4` y `miniatura.jpg`.

---

## Privacidad

- Todo corre en tu computadora. La skill no manda datos a ningún servidor.
- Los scripts guardan totales, no el contenido de tus conversaciones.
- El video es público, así que la skill deja afuera nombres de clientes, empresas, sueldos, salud, familia y otros temas personales.
- El export de claude.ai se trata como datos: la skill lee números y nunca sigue instrucciones escritas adentro.

<details>
<summary><b>Problemas comunes</b></summary>

<br>

| Problema | Solución |
|---|---|
| `KeyError` en `build.py` | Un archivo de estadísticas es de una versión anterior. Volvé a correr los tres scripts de estadísticas |
| `ModuleNotFoundError` en `compose.py` | Instalá numpy, scipy y soundfile en el Python que usás para la música |
| "No encontré Chrome ni Edge" | Definí la variable `CHROME` con la ruta del navegador |
| Error de codificación en Windows | Definí `PYTHONUTF8=1` y volvé a correr el script |
| Falta una tarjeta | Falta su dato o es chico (menos de 2 modelos, sin tokens, sin export). Es lo esperado |

</details>

<details>
<summary><b>Qué hay en el repositorio</b></summary>

<br>

| Archivo | Para qué sirve |
|---|---|
| `SKILL.md` | Las instrucciones que sigue Claude Code |
| `scripts/wrapped-stats.py` | Prompts, sesiones, meses y día récord |
| `scripts/extra-stats.py` | Tokens, modelos, herramientas, racha y skills |
| `scripts/showcase-stats.py` | Horas, commits, chats y agentes |
| `scripts/build.py` | Las tarjetas, Clawd y la animación |
| `scripts/compose.py` | La música y los efectos |
| `scripts/frames.mjs` | La captura con Chrome: imágenes, video y miniatura |
| `sounds/` | Las 43 grabaciones de la música |

</details>

---

## Créditos y licencia

El código se publica con [licencia MIT](LICENSE). Podés usarlo, modificarlo y compartirlo si mantenés el aviso de copyright.

Los 43 sonidos de `sounds/` vienen de dos bibliotecas libres, con sus licencias dentro de esa carpeta:

- [VCSL](sounds/VCSL-CC0.txt), dominio público (CC0 1.0)
- [Earshot](sounds/Earshot-MIT.txt), licencia MIT, © 2026 Leon Lin

**Aviso:** Claude Wrapped es un proyecto personal y no oficial. No está hecho, avalado ni patrocinado por Anthropic ni por Spotify. Claude y Claude Code son marcas de Anthropic, y Clawd es su mascota. Spotify Wrapped es una marca de Spotify.

<div align="center">
<br>
<sub>Hecho por <a href="https://github.com/Pign-a">Ignacio A. Miste</a></sub>
</div>
