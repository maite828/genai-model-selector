"""Privilege-boundary regression and explicit Python-vs-OS guard semantics."""
import json
import subprocess
import sys
import unittest
from evaluation.privacy import packet_transport_v2 as probe

class PacketTransportV2Tests(unittest.TestCase):
    def test_controller_guard_rejects_external_ip_and_dns(self):
        for event,args in [('socket.connect',(object(),('192.0.2.1',443))),
                           ('socket.connect',(object(),('2001:db8::1',443))),
                           ('socket.getaddrinfo',('example.com',443,0,0,0))]:
            with self.assertRaises(PermissionError):probe.controller_audit(event,args)

    def test_controller_guard_allows_loopback_and_local_unix_IPC(self):
        for event,args in [('socket.connect',(object(),('127.0.0.1',8766))),
                           ('socket.connect',(object(),('::1',11435))),
                           ('socket.connect',(object(),'/tmp/synthetic-local-socket')),
                           ('socket.getaddrinfo',('localhost',8766,0,0,0))]:
            probe.controller_audit(event,args)

    def test_privileged_helpers_cannot_enter_restricted_command(self):
        for argv in [[],['/usr/bin/sudo','-n','true'],['/usr/sbin/tcpdump','-D']]:
            with self.assertRaises(ValueError):probe.restricted_command(argv)

    @unittest.skipUnless(sys.platform=='darwin','Native macOS permission boundary')
    def test_native_sudo_executes_outside_and_is_denied_inside_OS_containment(self):
        # -n never asks for a password or grants authorization. A nonzero exit
        # because no authorization is cached still proves the executable started.
        outside=subprocess.run(['/usr/bin/sudo','-n','/usr/bin/true'],capture_output=True,timeout=10)
        self.assertIn(outside.returncode,(0,1))
        code="import subprocess,json\ntry:\n p=subprocess.run(['/usr/bin/sudo','-n','/usr/bin/true'],capture_output=True);print(json.dumps({'exec_denied':False}))\nexcept PermissionError as e:print(json.dumps({'exec_denied':True,'errno':e.errno}))"
        value=json.loads(subprocess.check_output(probe.restricted_command([sys.executable,'-c',code]),text=True,timeout=10))
        self.assertEqual(value,{'exec_denied':True,'errno':1})

    @unittest.skipUnless(sys.platform=='darwin','Native macOS network containment')
    def test_child_network_denial_is_actual_OS_control(self):
        self.assertEqual(probe.restricted_control(),{'connected':False,'errno':1})

if __name__=='__main__':unittest.main()
