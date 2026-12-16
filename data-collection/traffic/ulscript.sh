#!/bin/bash
# UL iperf traffic from the UE to the core (UPF at 10.45.0.1)
iperf -c 10.45.0.1 -u -b 8.0M -i 1 -t 29
#iperf -c 10.45.0.1 -u -b 13.5M -i 1 -t 32
#iperf -c 10.45.0.1 -u -b 10.0M -i 1 -t 25
#iperf -c 10.45.0.1 -u -b 17M -i 1 -t 4
#iperf -c 10.45.0.1 -u -b 5.3M -i 1 -t 30
#iperf -c 10.45.0.1 -u -b 18.8M -i 1 -t 30
#iperf -c 10.45.0.1 -u -b 20M -i 1 -t 25
#iperf -c 10.45.0.1 -u -b 13.5M -i 1 -t 20
#iperf -c 10.45.0.1 -u -b 2M -i 1 -t 25
#iperf -c 10.45.0.1 -u -b 24M -i 1 -t 20
python3 "$(dirname "$0")/../influxdb/rr.py"


#iperf -c 10.45.0.1 -u -b 7M -i 1 -t 20
#iperf -c 10.45.0.1 -u -b 9M -i 1 -t 4
#iperf -c 10.45.0.1 -u -b 11.2M -i 1 -t 4
#iperf -c 10.45.0.1 -u -b 19M -i 1 -t 4
#iperf -c 10.45.0.1 -u -b 21M -i 1 -t 40


#iperf -c 10.45.0.1 -u -b 21M -i 1 -t 4
#iperf -c 10.45.0.1 -u -b 23M -i 1 -t 40
#iperf -c 10.45.0.1 -u -b 11M -i 1 -t 600
#iperf -c 10.45.0.1 -u -b 12M -i 1 -t 600
#iperf -c 10.45.0.1 -u -b 13M -i 1 -t 600
#iperf -c 10.45.0.1 -u -b 14M -i 1 -t 600
