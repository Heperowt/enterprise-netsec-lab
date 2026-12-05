#!/bin/sh
set -e
mkdir -p /var/log/suricata
while [ ! -d /sys/class/net/eth1 ] || [ "$(cat /sys/class/net/eth1/operstate)" = "down" ]; do
    sleep 1
done
exec suricata -c /etc/suricata/suricata.yaml -S /etc/suricata/rules/local.rules -k none -i eth1 -l /var/log/suricata
