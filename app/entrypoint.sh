#!/bin/sh
# Runs as uid 10001 (compose `user`). /data on a fresh volume is copied from the image, owned by that user.
set -e
cd /app
exec uvicorn main:app --host 0.0.0.0 --port 8096
