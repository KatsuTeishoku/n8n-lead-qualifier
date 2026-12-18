#!/bin/sh
set -e
mkdir -p /data
chown lead:lead /data
exec gosu lead uvicorn main:app --host 0.0.0.0 --port 8096
