#!/bin/bash
#runs the python
./venv/bin/python main.py
# fetches newest file and sets that as wallpaper for kde
TARGET_DIR="wallpaper"
cd "$TARGET_DIR" || exit 1
newest_name=$(ls -1tp | grep -v '/$' | head -n 1)
if [ -n "$newest_name" ]; then
    newest_file=$(realpath "$newest_name")
    # if want to make work on non kde de change the line below 
    qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript '
    var d = desktops()[0];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = Array("Wallpaper", "org.kde.image", "General");
    d.writeConfig("Image", "file://'"$newest_file"'");
    '

fi
#removes ones older than 5 days 
ls -1tp | grep -v '/$' | tail -n +6 | xargs -d '\n' -r rm --
