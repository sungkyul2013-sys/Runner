# looks.sh name actor style yaw dist ty spp w h extra-json
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate; cd /home/user/Runner/su-film/src
python look.py -- "{\"base\":\"$S/actors/$2/base.npz\",\"maps\":\"$S/actors/$2/maps\",\"hair\":{\"base\":\"$S/actors/$2/base.npz\",\"canon\":\"$S/assets/gnm/canon_base.npz\",\"style\":\"$3\",\"density\":${DENS:-1}},\"out\":\"$S/renders/look/$1.jpg\",\"yaw\":$4,\"dist\":$5,\"target\":[0,-0.10,$6],\"spp\":$7,\"res\":[$8,$9]${10}}" 2>&1 | grep -E "built|rendered|Error|Traceback|line |File"
