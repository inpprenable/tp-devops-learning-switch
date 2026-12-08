#!/bin/sh
# Conteneur switch : un bridge Open vSwitch relié au contrôleur POX.
# Chaque client N branche son câble sur l'interface s1-ethN de ce conteneur
# (voir client.sh), qui devient le port N du switch.
set -eu

service openvswitch-switch start > /dev/null
ovs-vsctl --may-exist add-br br0 \
  -- set bridge br0 protocols=OpenFlow10 fail-mode=secure

# OVS veut une adresse IP, pas un nom
pox_ip=$(getent hosts pox | awk '{print $1}')
ovs-vsctl set-controller br0 "tcp:$pox_ip:6633"

# Attendre le câble de chaque client, puis le brancher
for n in 1 2 3; do
  until ip link show "s1-eth$n" > /dev/null 2>&1; do sleep 0.2; done
  ip link set "s1-eth$n" up
  ovs-vsctl add-port br0 "s1-eth$n" -- set interface "s1-eth$n" ofport_request="$n"
done

# Prêt quand le switch est connecté au contrôleur
until ovs-vsctl show | grep -q "is_connected: true"; do sleep 0.5; done
touch /tmp/pret
exec sleep infinity
