"""Isolated tests: never execute firewall commands or start Tor."""
import importlib
import io
import subprocess
import sys
import types
import unittest
from unittest.mock import patch

if sys.platform != 'linux':
    sys.modules.setdefault('pwd', types.ModuleType('pwd'))
manager_module = importlib.import_module('ip_tables')
from ip_tables import TorIPChanger


class SessionTests(unittest.TestCase):
    def test_only_owned_chains_are_removed(self):
        manager = TorIPChanger()
        manager.owned = manager.chain_specs()
        with patch.object(manager, 'run') as run, patch.object(
                manager_module.subprocess, 'run', return_value=types.SimpleNamespace(returncode=0)):
            manager.restore_firewall()
        self.assertEqual(manager.owned, [])
        self.assertEqual(run.call_count, 9)
        for call in run.call_args_list:
            args = call.args
            self.assertNotIn('-P', args)
            self.assertTrue('TIPC_NAT' in args or 'TIPC_OUT' in args)

    def test_failure_preserves_cleanup_ownership(self):
        manager = TorIPChanger()
        manager.owned = [('iptables', 'nat', manager.NAT)]
        with patch.object(manager, 'run', side_effect=RuntimeError('failure')), patch.object(
                manager_module.subprocess, 'run', return_value=types.SimpleNamespace(returncode=0)):
            with self.assertRaises(RuntimeError):
                manager.restore_firewall()
        self.assertEqual(len(manager.owned), 1)

    def test_filters_activate_before_nat(self):
        manager = TorIPChanger()
        with patch.object(manager, 'run') as run:
            manager.install_firewall('123')
        jumps = [c.args for c in run.call_args_list if '-I' in c.args]
        self.assertEqual([c[4] for c in jumps], ['filter', 'filter', 'nat'])
        ipv6 = [c.args for c in run.call_args_list if c.args[0] == 'ip6tables']
        self.assertTrue(any('REJECT' in c for c in ipv6))

    def test_firewall_command_failure_propagates(self):
        manager = TorIPChanger()
        with patch.object(manager, 'run', side_effect=subprocess.CalledProcessError(1, 'iptables')):
            with self.assertRaises(subprocess.CalledProcessError):
                manager.install_firewall('123')

    def test_direct_connection_is_rejected(self):
        manager = TorIPChanger()
        response = io.BytesIO(b'{"IP":"192.0.2.1","IsTor":false}')
        with patch.object(manager_module.urllib.request, 'build_opener') as factory:
            factory.return_value.open.return_value = response
            with self.assertRaises(RuntimeError):
                manager.get_ip_info()

    def test_verified_exit_is_recorded(self):
        manager = TorIPChanger()
        response = io.BytesIO(b'{"IP":"192.0.2.2","IsTor":true}')
        with patch.object(manager_module.urllib.request, 'build_opener') as factory:
            factory.return_value.open.return_value = response
            self.assertEqual(manager.get_ip_info(), '192.0.2.2')
        self.assertEqual(manager.previous_ip, '192.0.2.2')


if __name__ == '__main__':
    unittest.main()
