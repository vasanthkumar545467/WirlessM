#!/usr/bin/env python3
"""
7COM2008 Wireless, Mobile and Cloud Networking - Coursework TASK 2
Student ID : 25091131
Assigned TCP pair : client H6 -> Server 2, TCP port 1121

Campus network linking the old building (Lecture Rooms A-D), the new
building (Lecture Rooms E-F) and the Server Room in a RING of 7 OpenFlow
switches, controlled by a remote ONOS controller.

   s1(A) - s2(B) - s3(C) - s4(D) - s7(Server Room) - s6(F) - s5(E) - s1(A)

  * One PC per lecture room (h1-h6), two servers in the server room.
  * All end devices on the Class B private network 172.16.0.0/16.
  * Links are 100 Mbit/s (TCLink) so the TCP result can be interpreted.

Before running: start ONOS and activate
    org.onosproject.openflow  org.onosproject.fwd  org.onosproject.proxyarp

Run:      sudo python3 task2_sdn_ring_onos.py [ONOS_IP]   (default 127.0.0.1)
Clean up: sudo mn -c
"""

import sys

from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import RemoteController, OVSKernelSwitch
from mininet.link import TCLink
from mininet.cli import CLI
from mininet.log import setLogLevel, info

TCP_PORT = 1121
LINK = dict(bw=100, delay='1ms')        # 100 Mbit/s campus links


class CampusRingTopo(Topo):
    "Two buildings and a server room joined in a ring."

    def build(self):
        # ---- Switches: one per room. dpid gives a readable ONOS device ID
        sA = self.addSwitch('s1', dpid='0000000000000001', protocols='OpenFlow13')  # Lecture Room A
        sB = self.addSwitch('s2', dpid='0000000000000002', protocols='OpenFlow13')  # Lecture Room B
        sC = self.addSwitch('s3', dpid='0000000000000003', protocols='OpenFlow13')  # Lecture Room C
        sD = self.addSwitch('s4', dpid='0000000000000004', protocols='OpenFlow13')  # Lecture Room D
        sE = self.addSwitch('s5', dpid='0000000000000005', protocols='OpenFlow13')  # Lecture Room E
        sF = self.addSwitch('s6', dpid='0000000000000006', protocols='OpenFlow13')  # Lecture Room F
        sS = self.addSwitch('s7', dpid='0000000000000007', protocols='OpenFlow13')  # Server Room

        # ---- Hosts: Class B /16 addresses, fixed MACs (Table 3)
        h1 = self.addHost('h1', ip='172.16.1.1/16', mac='00:00:00:00:00:01')
        h2 = self.addHost('h2', ip='172.16.1.2/16', mac='00:00:00:00:00:02')
        h3 = self.addHost('h3', ip='172.16.1.3/16', mac='00:00:00:00:00:03')
        h4 = self.addHost('h4', ip='172.16.1.4/16', mac='00:00:00:00:00:04')
        h5 = self.addHost('h5', ip='172.16.1.5/16', mac='00:00:00:00:00:05')
        h6 = self.addHost('h6', ip='172.16.1.6/16', mac='00:00:00:00:00:06')
        server1 = self.addHost('server1', ip='172.16.2.1/16', mac='00:00:00:00:00:11')
        server2 = self.addHost('server2', ip='172.16.2.2/16', mac='00:00:00:00:00:12')

        # ---- Access links (host -> room switch)
        for host, sw in ((h1, sA), (h2, sB), (h3, sC), (h4, sD),
                         (h5, sE), (h6, sF), (server1, sS), (server2, sS)):
            self.addLink(host, sw, **LINK)

        # ---- Ring backbone
        ring = [sA, sB, sC, sD, sS, sF, sE]
        for i, sw in enumerate(ring):
            self.addLink(sw, ring[(i + 1) % len(ring)], **LINK)


def run():
    onos_ip = sys.argv[1] if len(sys.argv) > 1 else '127.0.0.1'

    net = Mininet(topo=CampusRingTopo(), switch=OVSKernelSwitch,
                  link=TCLink, controller=None, autoSetMacs=False)
    net.addController('c0', controller=RemoteController,
                      ip=onos_ip, port=6653)

    info('*** Starting network (ONOS at %s:6653)\n' % onos_ip)
    net.start()

    info('\n*** Useful commands (Task 2 evidence)\n')
    info('  pingall                    # run twice: first run lets ONOS learn hosts\n')
    info('  xterm server2 h6\n')
    info('    server2: iperf -s -p %d -i 1\n' % TCP_PORT)
    info('    h6     : iperf -c 172.16.2.2 -p %d -t 120 -i 1\n' % TCP_PORT)
    info('  ONOS GUI: http://localhost:8181/onos/ui  (user onos / rocks)\n\n')

    CLI(net)
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    run()
