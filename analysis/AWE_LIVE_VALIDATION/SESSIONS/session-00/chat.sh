#!/bin/bash
# usage: chat.sh '<command>'
export DISPLAY=:0
W=$(xdotool search --name Minecraft | head -1)
[ -z "$W" ] && { echo "no window"; exit 1; }
xdotool windowactivate "$W"; xdotool windowraise "$W"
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
