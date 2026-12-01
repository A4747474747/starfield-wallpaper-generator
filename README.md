A starfield wallpaper generator that uses the HYG catalog (Copyright (c) David Nash / The Astronomy Nexus) and picks a random star with a slight preference to stars with names and renders a view from there pointing at Sol III. The render has bloom for brighter stars varying brightness based off star luminosity and distance a slight blue green gradient for the background.

a demo link
https://youtu.be/AJi21jfO6ls

### Setup
Linux: python3 -m venv .venv

Windows: python -m venv .venv

actvate env

bash: source .venv/bin/activate


fish: source .venv/bin/activate.fish


cmd: .venv\Scripts\activate.bat

Install packages: pip install -r requirements.txt

python3 main.py

python main.py

Example One (2281.1 Light Years from Earth)
![](Assets/HYG_star_5402.png)
Example Two (97.6 Light Years from Earth)
![](Assets/HYG_star_33125.png)
Example Three (Unknown but far)
![](Assets/HYG_star_112521.png)
