[English](README.md) | [Polski](README.pl.md)

# Tetris (GTK4 & Terminal)

Klasyczna gra Tetris napisana w Pythonie w dwóch wariantach: okienkowym (**GTK4**) oraz terminalowym (**curses**). Projekt powstał przy użyciu Claude Code na systemie Pop!_OS.

## Funkcje
- Wszystkie 7 standardowych tetromino z systemem obrotu i odbić od ścian (*wall kicks*)
- Podgląd następnego klocka, punktacja oraz progresja poziomów
- Dwa tryby uruchamiania: graficzny (`tetris_gtk.py`) i konsolowy (`tetris.py`)
- Zestaw testów jednostkowych (`test_tetris.py`)

## Uruchomienie

### Wersja terminalowa (wymaga tylko standardowej biblioteki Pythona)
```bash
python3 tetris.py
```

### Wersja okienkowa GTK4 (Pop!_OS / Ubuntu)
```bash
python3 tetris_gtk.py
```
*(Jeśli korzystasz z lokalnych plików typelib GObject Introspection, uruchom przez `GI_TYPELIB_PATH=/tmp/gir-local/usr/lib/x86_64-linux-gnu/girepository-1.0 python3 tetris_gtk.py`).*

### Testy jednostkowe
```bash
python3 -m unittest test_tetris.py
```

## Sterowanie
- **Strzałki Lewo / Prawo:** przesuwanie klocka
- **Strzałka w Górę:** obrót klocka
- **Strzałka w Dół:** szybsze opadanie
- **Spacja:** natychmiastowe upuszczenie (*hard drop*)
- **Q / Esc:** wyjście z gry

## Licencja

Projekt udostępniany na potrójnej licencji (do wyboru przez użytkownika):
- [Licencja MIT](LICENSE-MIT) (`MIT`)
- [Apache License 2.0](LICENSE-APACHE) (`Apache-2.0`)
- [GNU General Public License v3.0](LICENSE-GPL) (`GPL-3.0-or-later`)
