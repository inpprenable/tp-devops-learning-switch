#!/bin/sh
# Client N : un câble (paire veth) entre lui et le port N du switch.
#   eth0 (ici, 10.0.0.N, MAC 00:00:00:00:00:0N) <-> s1-ethN (dans le switch)
# Le switch est le processus 1 de l'espace de processus partagé (compose.yaml).
set -eu
n=$1
ip link add eth0 address "00:00:00:00:00:0$n" type veth \
  peer name "s1-eth$n" netns 1
ip addr add "10.0.0.$n/24" dev eth0
ip link set eth0 up
exec sleep infinity
