from dataclasses import dataclass
from pathlib import Path
from typing import List, Dict

import configparser

@dataclass
class Router:
    profile: str
    name: str
    host: str

def load_routers(path: str) -> List[Router]:
    config = configparser.ConfigParser()
    config.read(path)

    routers = []
    for section in config.sections():
        routers.append(Router(
            profile=section,
            name=config[section].get('name', ''),
            host=config[section].get('host', '')
        ))
    return routers

def load_secrets(path: str) -> Dict[str, str]:
    secrets = {}
    with open(path, 'r') as file:
        for line in file:
            if '=' in line and not line.strip().startswith('#'):
                key, value = line.strip().split('=', 1)
                secrets[key.strip()] = value.strip()
    return secrets

def build_ros_profiles(routers: List[Router], out_path: str, secret: str) -> str:
    with open(out_path, 'w', encoding='utf-8') as file:
        for router in routers:
            file.write(f'[{router.profile}]\n')
            file.write(f'name = {router.name}\n')
            file.write(f'host = {router.host}\n')
            file.write(f'user = watch_log_bot\n')
            file.write(f'auth = password\n')
            file.write(f'timeout = 20\n')
            file.write(f'secret = {secret}\n\n')
    return out_path
