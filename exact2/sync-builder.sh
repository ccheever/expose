#!/bin/bash
# Mirror this Expose checkout and its exact2 sibling to the Linux builder,
# side by side as on this machine (exact2 is a path dependency): builder:~/x2.
set -e
H=${EXPOSE_BUILDER:-fleet-expo-build-1000}
here=$(cd "$(dirname "$0")/.." && pwd)
ssh -o BatchMode=yes "$H" 'mkdir -p ~/x2'
rsync -a --delete --exclude target --exclude .git --exclude 'build/' --exclude .gradle --exclude local.properties \
  --exclude roms-etc --exclude notes-archive --exclude fonts --exclude /assets "$here/" "$H:x2/expose/"
rsync -a --delete --exclude target --exclude .git --exclude node_modules "$here/../exact2-expose/" "$H:x2/exact2-expose/"
