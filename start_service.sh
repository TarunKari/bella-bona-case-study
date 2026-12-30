#!/bin/zsh
# Starts the lead engine service that n8n calls. Stop with Ctrl+C.
cd "${0:A:h}"
exec .venv/bin/python service.py
