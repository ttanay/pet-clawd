<h1 align="center">pet-clawd</h1>

<p align="center">
  A tiny terminal toy: Clawd lives in your terminal, and you can pet it with your mouse.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/ttanay/pet-clawd/master/assets/clawd.svg" alt="Clawd with happy eyes and blushing cheeks, surrounded by floating hearts, with the caption purr~" width="560">
</p>

## Install

With [uv](https://docs.astral.sh/uv/):

```sh
uv tool install pet-clawd && pet-clawd
```

Or try it once without installing:

```sh
uvx pet-clawd
```

`pipx install pet-clawd` works too.

Then **click and drag on Clawd** to pet it.

### From source

```sh
git clone https://github.com/ttanay/pet-clawd.git
cd pet-clawd
python3 pet_clawd.py
```

## What Clawd does

| You | Clawd |
| --- | --- |
| Leave it alone | Blinks now and then and bobs gently |
| Click and drag on it | Happy `^ ^` eyes, raised arms, blushing cheeks, wiggles toward your stroke, hearts float up |
| Keep petting | Bounces and shows `✨ so happy ✨` |
| Let go | Stays content for a moment, then settles back to idle |

## Controls

| Key / action | Effect |
| --- | --- |
| Click and drag on Clawd | Pet |
| `q` or `Ctrl-C` | Quit and restore your terminal |

## Requirements

- **Python 3.8+**, with no dependencies (standard library only).
- **macOS or Linux**. It relies on `termios`, so it won't run in the native Windows console. Use WSL instead.
- **A terminal with truecolor and SGR mouse reporting.** Most modern terminals have both: GNOME Terminal, Konsole, kitty, WezTerm, Alacritty, iTerm2, and Windows Terminal (through WSL).

> [!TIP]
> If nothing happens when you drag inside **tmux**, turn mouse support on with `set -g mouse on`.

## How it works

Everything is in a single file, [`pet_clawd.py`](pet_clawd.py), with no curses. It:

- switches to the alternate screen and turns on SGR mouse reporting (`?1002h` / `?1006h`), so it receives presses, drags and releases;
- draws Clawd from a small pixel grid, where each pixel is two terminal cells coloured with 24-bit ANSI colours;
- runs a loop at about 20 fps: each drag over Clawd adds "pet energy", which decays over time and controls which reaction you see;
- restores your terminal when it exits, even after `Ctrl-C`.

## License

The code is released under the [MIT License](https://github.com/ttanay/pet-clawd/blob/master/LICENSE).

Clawd, the Claude logo and the Claude name belong to [Anthropic](https://www.anthropic.com). This is an unofficial fan project, not affiliated with or endorsed by Anthropic, and the MIT License doesn't grant any rights to them.
