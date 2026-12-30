#!/bin/zsh
# Starts n8n on this Mac only. Open http://localhost:5678 (stop with Ctrl+C).
export PATH="/opt/homebrew/opt/node@24/bin:$PATH"
export N8N_LISTEN_ADDRESS=127.0.0.1
export N8N_PORT=5678
export N8N_DIAGNOSTICS_ENABLED=false
export GENERIC_TIMEZONE=Europe/Berlin
exec "$HOME/.n8n-app/node_modules/.bin/n8n" start
