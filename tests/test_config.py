from pathlib import Path
from tempfile import NamedTemporaryFile
from unittest import TestCase
from logwatch.config import load_routers, load_secrets, build_ros_profiles, Router

class TestConfig(TestCase):
    def test_load_routers(self):
        with NamedTemporaryFile(mode='w+', delete=False) as f:
            f.write('''
[router1]
name = Router One
host = 192.168.1.1

[router2]
name = Router Two
host = 192.168.1.2
''')
            f_path = f.name

        routers = load_routers(f_path)
        self.assertEqual(len(routers), 2)
        self.assertEqual(routers[0].name, 'Router One')
        self.assertEqual(routers[0].host, '192.168.1.1')
        self.assertEqual(routers[1].name, 'Router Two')
        self.assertEqual(routers[1].host, '192.168.1.2')

        Path(f_path).unlink()

    def test_load_secrets(self):
        with NamedTemporaryFile(mode='w+', delete=False) as f:
            f.write('''
A=1
B=2
# comment
C=3
''')
            f_path = f.name

        secrets = load_secrets(f_path)
        self.assertEqual(secrets, {'A': '1', 'B': '2', 'C': '3'})

        Path(f_path).unlink()

    def test_build_ros_profiles(self):
        routers = [
            Router(profile='default', name='Router One', host='192.168.1.1'),
            Router(profile='default', name='Router Two', host='192.168.1.2')
        ]

        with NamedTemporaryFile(mode='w+', delete=False) as f:
            out_path = f.name

        build_ros_profiles(routers, out_path, 'secret')

        with open(out_path, 'r') as f:
            content = f.read()

        self.assertIn('user = watch_log_bot', content)
        self.assertIn('secret = secret', content)
        self.assertIn('host = 192.168.1.1', content)
        self.assertIn('host = 192.168.1.2', content)

        Path(out_path).unlink()

    def test_load_secrets_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            load_secrets('nonexistent_file.ini')

if __name__ == '__main__':
    from unittest import main
    main()


class TestBuildRosProfilesAuth(TestCase):
    def test_auth_and_timeout_written(self):
        import configparser
        import os
        import tempfile
        from logwatch.config import Router, build_ros_profiles
        out = os.path.join(tempfile.mkdtemp(), "p.ini")
        build_ros_profiles([Router(profile="mt-x", name="X", host="192.0.2.1")], out, "s.pass")
        cp = configparser.ConfigParser()
        cp.read(out, encoding="utf-8")
        self.assertEqual(cp["mt-x"]["auth"], "password")
        self.assertEqual(cp["mt-x"]["timeout"], "20")
        self.assertEqual(cp["mt-x"]["user"], "watch_log_bot")
