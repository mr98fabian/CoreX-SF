#!/bin/bash
# usage: run.sh UDID outdir
U=$1; OUT=$2; mkdir -p "$OUT"
xcrun simctl boot $U 2>/dev/null; xcrun simctl bootstatus $U -b >/dev/null 2>&1
xcrun simctl ui $U appearance dark
xcrun simctl status_bar $U override --time "9:41" --batteryState charged --batteryLevel 100 --cellularBars 4 --wifiBars 3 --dataNetwork wifi
xcrun simctl terminate $U com.korexf.app 2>/dev/null; xcrun simctl uninstall $U com.korexf.app 2>/dev/null
xcrun simctl install $U /tmp/korex-shots/App.app
xcrun simctl launch $U com.korexf.app
start=$(date +%s)
for pair in "4 01-login" "20 02-inicio-mision-del-dia" "34 03-planes" "42 04-planes-restaurar" "58 05-el-juez" "74 06-reloj-del-dinero" "90 07-calendario" "106 08-plan" "120 09-cuentas" "142 10-calculadora-web"; do
  set -- $pair
  while [ $(( $(date +%s) - start )) -lt $1 ]; do sleep 1; done
  xcrun simctl io $U screenshot "$OUT/$2.png" >/dev/null 2>&1 && echo "shot $2"
done
