#!/bin/sh
em++ core/api.cpp -std=c++17 -O2 -fexceptions --bind -sMODULARIZE -sEXPORT_ES6 -sENVIRONMENT=web,node -o web/wasm/core.js
