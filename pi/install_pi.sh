#!/bin/bash
# SiteLeader — Raspberry Pi installer (kept for old instructions): runs the common installer.
# Recommended:  wget -qO get.sh https://raw.githubusercontent.com/nikkpap/SiteLeader/main/get.sh && sudo bash get.sh
exec sudo bash "$(cd "$(dirname "$0")" && pwd)/siteleader-setup.sh" "$@"
