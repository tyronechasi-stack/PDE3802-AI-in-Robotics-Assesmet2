#!/bin/bash
# Starts the whole demo from a normal Pi terminal (the pde3802@ prompt):
#
#     bash ~/ros2_ws/src/tools/start_demo.sh
#     bash ~/ros2_ws/src/tools/start_demo.sh rviz:=false
#
# Press Ctrl+C to stop everything.

# This must run on the Pi itself, not inside the container
if ! command -v docker > /dev/null; then
  echo "Run this at the pde3802@ prompt, not root@. Type: exit"
  exit 1
fi

CONFIG=~/ros2_ws/src/pde3802_pose/config/objects.yaml
export DISPLAY=${DISPLAY:-:0}

# 1. Restart the container, which stops any old program still using the camera
cd ~/pde3802_docker || exit 1
docker compose up -d
docker compose restart ros

# 2. Find the webcam's current number and put it in the settings
CAM=$(readlink -f /dev/v4l/by-id/*index0 2> /dev/null | grep -o '[0-9]*$' | head -1)
if [ -z "$CAM" ]; then
  echo "No webcam found. Plug it in and run this again."
  exit 1
fi
sed -i "s/^  device: [0-9]*/  device: $CAM/" "$CONFIG"
echo "Webcam: /dev/video$CAM    Pi: $(vcgencmd measure_temp)"

# 3. Let the container open windows on this screen. The desktop can forget this
#    when no window is open, so keep renewing it for a minute while RViz starts.
allow_windows() {
  xhost +local: > /dev/null
  xhost +si:localuser:root > /dev/null
}
allow_windows
( for _ in $(seq 60); do sleep 1; allow_windows; done ) &
RENEW=$!
trap 'kill $RENEW 2> /dev/null' EXIT

# 4. Start the detector and RViz together
docker compose exec -e DISPLAY="$DISPLAY" ros bash -c \
  'source /opt/ros/jazzy/setup.bash && source /root/ros2_ws/install/setup.bash && ros2 launch pde3802_pose pose_demo.launch.py "$@"' _ "$@"
