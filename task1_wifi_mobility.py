#!/usr/bin/env python3
"""
7COM2008 Wireless, Mobile and Cloud Networking - Coursework TASK 1
Student ID : 25091131
Assigned UDP port : 5577

WiFi network with two access points (AP1, AP2) joined by a wired link
(linear topology) and two WiFi stations (STA1 and UDP).

  * Both APs: model DI524, WPA2, password = student ID, failMode standalone
  * Both APs advertise the same SSID (one ESS) on non-overlapping channels
    1 and 6, so STA1 can roam from AP1 to AP2 without re-keying by hand.
  * Stations use Class C private addresses (192.168.0.0/24).
  * STA1 moves from AP1's cell to AP2's cell between t = 10 s and t = 20 s
    (min_v = 1, max_v = 5). Distance 46 m in 10 s = 4.6 m/s (within 1-5).
  * wmediumd (interference mode) gives each station a distance-based RSSI.
    With path-loss exponent 4.5, AP1 is too weak to hold STA1 at (70,50),
    so STA1 moves to AP2. bgscan also looks for a stronger AP on the way.

Run:      sudo python3 task1_wifi_mobility.py
Clean up: sudo mn -c
"""

import sys

from mininet.log import setLogLevel, info
from mn_wifi.net import Mininet_wifi
from mn_wifi.cli import CLI
from mn_wifi.link import wmediumd
from mn_wifi.wmediumdConnector import interference

STUDENT_ID = '25091131'          # used as the WPA2 password
SSID = 'UH-WiFi-25091131'        # one SSID for both APs (same ESS)
UDP_PORT = 5577                  # assigned UDP port


def topology(args):
    "Build, start and hand over to the Mininet-WiFi CLI."

    # wmediumd interference mode -> realistic signal levels for roaming
    net = Mininet_wifi(link=wmediumd, wmediumd_mode=interference)

    info('*** Creating stations\n')
    # STA1: mobile station. No fixed position: mobility sets it.
    # bgscan: scan every 5 s when RSSI < -60 dBm, every 10 s otherwise,
    # and roam to the stronger AP with the same SSID.
    sta1 = net.addStation('sta1', mac='00:00:00:00:00:01',
                          ip='192.168.0.1/24',
                          passwd=STUDENT_ID, encrypt='wpa2',
                          min_v=1, max_v=5,
                          bgscan_threshold=-60, s_inverval=5,
                          l_interval=10, bgscan_module='simple')

    # UDP: fixed station that runs the iperf UDP server, inside AP2's cell
    udp = net.addStation('UDP', mac='00:00:00:00:00:02',
                         ip='192.168.0.2/24',
                         passwd=STUDENT_ID, encrypt='wpa2',
                         position='85,40,0')

    info('*** Creating access points\n')
    # datapath='user': with the kernel datapath, Open vSwitch takes the WPA2
    # handshake (EAPOL) frames before hostapd, so STA1 could not join an AP.
    ap1 = net.addAccessPoint('ap1', mac='00:00:00:00:01:01', ssid=SSID,
                             mode='g', channel='1', model='DI524',
                             range=35, passwd=STUDENT_ID, encrypt='wpa2',
                             failMode='standalone', datapath='user',
                             position='20,50,0')
    ap2 = net.addAccessPoint('ap2', mac='00:00:00:00:01:02', ssid=SSID,
                             mode='g', channel='6', model='DI524',
                             range=35, passwd=STUDENT_ID, encrypt='wpa2',
                             failMode='standalone', datapath='user',
                             position='80,50,0')

    info('*** Configuring propagation model\n')
    # model='DI524' fixes the transmit power at 14 dBm, so range=35 only sets
    # the circle in the graph. The exponent decides the real coverage:
    # at 50 m from AP1, exp=4 gives about -84 dBm (STA1 can stay on AP1),
    # exp=4.5 gives about -93 dBm (too weak, so STA1 moves to AP2).
    net.setPropagationModel(model='logDistance', exp=4.5)

    info('*** Configuring WiFi nodes\n')
    net.configureWifiNodes()

    info('*** Creating the wired AP1 <-> AP2 link (linear topology)\n')
    net.addLink(ap1, ap2)

    if '-p' not in args:                       # -p = run without the plot
        net.plotGraph(max_x=100, max_y=100)

    info('*** Configuring mobility (STA1 moves 10 s -> 20 s)\n')
    net.startMobility(time=0)
    net.mobility(sta1, 'start', time=10, position='24,50,0')
    net.mobility(sta1, 'stop', time=20, position='70,50,0')
    net.stopMobility(time=21)

    info('*** Starting network\n')
    net.build()
    ap1.start([])          # standalone: OVS learns MACs, no controller
    ap2.start([])

    info('\n*** Useful commands (Task 1 evidence)\n')
    info('  sta1 iw dev sta1-wlan0 link       # AP that STA1 is connected to\n')
    info('    expected after about 40 s: 00:00:00:00:01:02 (AP2), freq 2437\n')
    info('    if it still shows AP1, switch by hand:\n')
    info('      sta1 wpa_cli -i sta1-wlan0 scan\n')
    info('      sta1 wpa_cli -i sta1-wlan0 roam 00:00:00:00:01:02\n')
    info('  sta1 ping -c 10 192.168.0.2       # STA1 <-> UDP\n')
    info('  xterm sta1 UDP\n')
    info('    UDP : iperf -s -u -p %d -i 1\n' % UDP_PORT)
    info('    sta1: iperf -c 192.168.0.2 -u -p %d -b 10M -t 120 -i 1\n\n'
         % UDP_PORT)

    info('*** Running CLI\n')
    CLI(net)

    info('*** Stopping network\n')
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    topology(sys.argv)
