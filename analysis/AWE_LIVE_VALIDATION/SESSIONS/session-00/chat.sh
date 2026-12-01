#!/bin/bash
# usage: chat.sh '<command>'
# Deterministically targets the Minecraft game window.  There is a Firefox
# window whose title also contains "Minecraft", so name matching with
# `head -1` is unsafe.  Select by WM_CLASS instead.
export DISPLAY=:0

W=""
for w in $(xdotool search --class 'Minecraft' 2>/dev/null); do
  cls=$(xprop -id "$w" WM_CLASS 2>/dev/null)
  case "$cls" in
    *'"Minecraft'*) W="$w"; break ;;
  esac
done

if [ -z "$W" ]; then
  # Fallback: match the window owned by the running KnotClient JVM.
  GPID=$(pgrep -f 'net.fabricmc.loader.impl.launch.knot.KnotClient' | head -1)
  if [ -n "$GPID" ]; then
    for w in $(xdotool search --name 'Minecraft' 2>/dev/null); do
      if [ "$(xdotool getwindowpid "$w" 2>/dev/null)" = "$GPID" ]; then W="$w"; break; fi
    done
  fi
fi

[ -z "$W" ] && { echo "no Minecraft game window"; exit 1; }

xdotool windowactivate "$W"; xdotool windowraise "$W"
sleep 0.4
ACTIVE=$(xdotool getactivewindow 2>/dev/null)
if [ "$ACTIVE" != "$W" ]; then echo "failed to focus game window $W (active=$ACTIVE)"; exit 2; fi

eval $(xdotool getwindowgeometry --shell "$W")
xdotool mousemove $((X+WIDTH/2)) $((Y+HEIGHT/2)) click 1
sleep 0.3
xdotool key --clearmodifiers t
sleep 0.5
xdotool key --clearmodifiers ctrl+a
sleep 0.15
printf '%s' "$1" | xclip -selection clipboard
xdotool key --clearmodifiers ctrl+v
sleep 0.35
xdotool key --clearmodifiers Return
sleep 0.5
