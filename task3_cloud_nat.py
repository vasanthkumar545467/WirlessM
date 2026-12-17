#!/usr/bin/env python3
"""
7COM2008 Wireless, Mobile and Cloud Networking - Coursework TASK 3
Student ID : 25091131

Cloud emulation: H1 and H2 on a chain of three switches, with a NAT node
behind s3 that connects the emulated network to the Internet (the "cloud").
H1 then opens the static website hosted on render.com from its xterm.

    h1 --+
         +-- s1 ---- s2 ---- s3 ---- nat0 ---- VM uplink ---- Internet / render.com
    h2 --+

  * Mininet subnet 192.168.100.0/24, NAT gateway 192.168.100.254
  * NAT = iptables MASQUERADE + IP forwarding on the VM (Mininet NAT node)
  * Switches run in standalone mode (MAC learning), no controller needed
  * H1 and H2 get their own resolv.conf (8.8.8.8 / 8.8.4.4) inside their
    mount namespace, so DNS works without changing the VM's settings.

Run:      sudo python3 task3_cloud_nat.py [https://uh-cloud-25091131.onrender.com]
Clean up: sudo mn -c
"""

import os
import sys

from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import OVSKernelSwitch
from mininet.cli import CLI
from mininet.log import setLogLevel, info

SITE_URL = 'https://uh-cloud-25091131.onrender.com'   # Task 3 website
RESOLV = '/tmp/mn_task3_resolv.conf'


class CloudTopo(Topo):
    "Two hosts, three switches in a line (Figure 3)."

    def build(self):
        s1 = self.addSwitch('s1', failMode='standalone')
        s2 = self.addSwitch('s2', failMode='standalone')
        s3 = self.addSwitch('s3', failMode='standalone')
        h1 = self.addHost('h1', ip='192.168.100.1/24', mac='00:00:00:00:00:01')
        h2 = self.addHost('h2', ip='192.168.100.2/24', mac='00:00:00:00:00:02')
        self.addLink(h1, s1)
        self.addLink(h2, s1)
        self.addLink(s1, s2)
        self.addLink(s2, s3)


def set_dns(host):
    "Give one host public DNS servers, visible only inside its namespace."
    host.cmd('mount --bind %s /etc/resolv.conf' % RESOLV)


def run():
    url = sys.argv[1] if len(sys.argv) > 1 else SITE_URL

    with open(RESOLV, 'w') as f:
        f.write('nameserver 8.8.8.8\nnameserver 8.8.4.4\n')

    net = Mininet(topo=CloudTopo(), switch=OVSKernelSwitch,
                  controller=None, ipBase='192.168.100.0/24',
                  autoSetMacs=False)

    # NAT node in the root namespace, attached to s3. addNAT also sets the
    # default route of h1 and h2 to 192.168.100.254.
    s3 = net.get('s3')
    net.addNAT(name='nat0', connect=s3, ip='192.168.100.254/24').configDefault()

    net.start()

    for name in ('h1', 'h2'):
        set_dns(net.get(name))

    h1 = net.get('h1')
    info('\n*** Quick internet check from h1\n')
    info(h1.cmd('ping -c 3 8.8.8.8'))

    info('\n*** Useful commands (Task 3 evidence)\n')
    info('  h1 ip route                 # default via 192.168.100.254\n')
    info('  h1 ping -c 4 google.com     # DNS + Internet\n')
    info('  xterm h1\n')
    info('    curl %s\n' % url)
    info('    lynx %s          (or: w3m %s)\n\n' % (url, url))

    CLI(net)
    net.stop()
    if os.path.exists(RESOLV):
        os.remove(RESOLV)


if __name__ == '__main__':
    setLogLevel('info')
    run()
