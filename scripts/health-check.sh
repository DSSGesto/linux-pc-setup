#!/bin/bash
# Bilant de sanatate hardware — ruleaza ca root
set -u
export DEBIAN_FRONTEND=noninteractive

echo "==== instalez unelte (smartmontools, nvme-cli, lm-sensors) ===="
apt-get install -y -q smartmontools nvme-cli lm-sensors >/dev/null 2>&1 && echo "OK"

echo
echo "######## NVMe 990 PRO 2TB (Linux) ########"
nvme smart-log /dev/nvme2n1 2>/dev/null | grep -Ei "critical_warning|temperature|available_spare|percentage_used|data_units_written|power_on_hours|unsafe_shutdowns|media_errors"
echo
echo "######## NVMe 980 PRO 1TB (Windows) ########"
nvme smart-log /dev/nvme0n1 2>/dev/null | grep -Ei "critical_warning|temperature|available_spare|percentage_used|data_units_written|power_on_hours|unsafe_shutdowns|media_errors"
echo
echo "######## NVMe 970 EVO Plus 250GB ########"
nvme smart-log /dev/nvme1n1 2>/dev/null | grep -Ei "critical_warning|temperature|available_spare|percentage_used|data_units_written|power_on_hours|unsafe_shutdowns|media_errors"
echo
echo "######## SATA SSD 860 EVO 500GB ########"
smartctl -a /dev/sdb 2>/dev/null | grep -Ei "overall-health|Wear_Leveling|Total_LBAs_Written|Power_On_Hours|Reallocated_Sector|Temperature_Cel|Used_Rsvd" | head -8
echo
echo "######## HDD Seagate 8TB (ST8000VX010) ########"
smartctl -a /dev/sda 2>/dev/null | grep -Ei "overall-health|Reallocated_Sector|Current_Pending|Offline_Uncorrect|Power_On_Hours|Temperature_Cel|Spin_Retry|UDMA_CRC" | head -10
echo
echo "######## SENZORI (CPU/GPU/placa) ########"
sensors 2>/dev/null | grep -Ei "Tctl|Tccd|edge|junction|mem:|fan|Composite|PPT" | head -14
echo
echo "######## ERORI HARDWARE in jurnal (MCE/WHEA — important dupa PBO/CO!) ########"
journalctl -k --no-pager 2>/dev/null | grep -ciE "mce|machine check|hardware error|corrected error" | xargs -I{} echo "linii cu posibile erori MCE (toate boot-urile curente): {}"
journalctl -k --no-pager 2>/dev/null | grep -iE "mce|machine check|hardware error" | tail -3
echo
echo "==== GATA ===="
