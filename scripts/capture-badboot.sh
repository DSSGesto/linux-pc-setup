#!/bin/bash
# Capture logs of a FAILED GNOME boot (wallpaper, no panel/dock/cursor).
# Ruleaza din TTY (Ctrl+Alt+F3) chiar cand vezi ecranul stricat:  bash ~/capture-badboot.sh
# Sau, daca ai repornit deja intr-o sesiune buna, ruleaza-l oricum: citeste boot-ul precedent (-1).

set -u
OUT="$HOME/badboot.txt"
# Daca esti IN boot-ul stricat, boot-ul curent (0) e cel relevant.
# Daca ai repornit deja, boot-ul stricat e cel precedent (-1). Le luam pe ambele.
{
  echo "########## BOOT CURENT (-b 0) ##########"
  echo "### cmdline"; journalctl -b 0 -k 2>/dev/null | grep -m1 "Command line:"
  echo "### gnome-shell / mutter / gdm / session"
  journalctl -b 0 2>/dev/null | grep -iE 'gnome-shell|mutter|gdm|gnome-session|GNOME Shell started|flip|atomic|cursor|frame clock|stage|Wayland|EGL|JS ERROR|segfault|coredump|Xwayland'
  echo
  echo "########## BOOT PRECEDENT (-b -1) ##########"
  echo "### cmdline"; journalctl -b -1 -k 2>/dev/null | grep -m1 "Command line:"
  echo "### gnome-shell / mutter / gdm / session"
  journalctl -b -1 2>/dev/null | grep -iE 'gnome-shell|mutter|gdm|gnome-session|GNOME Shell started|flip|atomic|cursor|frame clock|stage|Wayland|EGL|JS ERROR|segfault|coredump|Xwayland'
  echo
  echo "########## amdgpu / DRM (ambele boot-uri) ##########"
  for b in 0 -1; do
    echo "--- boot $b ---"
    journalctl -b $b -k 2>/dev/null | grep -iE 'amdgpu 0000:03:00|\[drm\].*(error|fail|timeout|reset|hang|fault)|gpu reset|ring .*timeout'
  done
} > "$OUT" 2>&1

echo "Gata. Log salvat in: $OUT"
echo "Deschide un terminal in ~/Projects si porneste 'claude', apoi spune-i: 'boot-ul a esuat, logul e in ~/badboot.txt'"
echo
echo "Ca sa recuperezi desktopul ACUM fara reboot complet, poti incerca:"
echo "   sudo systemctl restart gdm"
