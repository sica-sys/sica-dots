#!/usr/bin/env bash
if nordvpn status 2>/dev/null|grep -qiE '^[[:space:]]*status:[[:space:]]*connected'; then nordvpn disconnect; else nordvpn connect; fi
