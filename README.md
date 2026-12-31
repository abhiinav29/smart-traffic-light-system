# Smart Traffic Light Control System

A Python simulation of a four-way junction that compares adaptive signal timing with a fixed timer.

## Features
- Adaptive (rule-based) and fixed-timer modes
- Ambulance priority in adaptive mode
- Rush hour traffic, live statistics and queue chart

## Setup (Windows, VS Code terminal)
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python visual_ui.py

If `pygame` fails to install, run `pip install pygame-ce` instead.
If activation is blocked in PowerShell, use Command Prompt.

Console comparison: `python traffic_sim.py`

## Controls
SPACE pause, E ambulance, F switch mode, UP/DOWN speed, ESC exit.

## Files
- `visual_ui.py`: Pygame interface
- `traffic_sim.py`: traffic, controllers and statistics
