import subprocess
import requests
import time
from stem import Signal
from stem.control import Controller

class TorManager:
    def __init__(self):
        self.tor_process = None
        self.tor_port = 9050
        self.control_port = 9051
        self.tor_password = "minhasenha"  # Altere para uma senha segura

    def start_tor(self):
        try:
            # Inicia o processo do Tor
            self.tor_process = subprocess.Popen([
                'tor',
                '--SocksPort', str(self.tor_port),
                '--ControlPort', str(self.control_port),
                '--HashedControlPassword', self._hash_password(self.tor_password),
                '--RunAsDaemon', '1'
            ])
            
            # Aguarda o Tor inicializar
            time.sleep(5)
            
            return self.check_tor_status()
        except Exception as e:
            print(f"Erro ao iniciar Tor: {e}")
            return False

    def stop_tor(self):
        try:
            if self.tor_process:
                self.tor_process.terminate()
                self.tor_process.wait()
                self.tor_process = None
            return True
        except Exception as e:
            print(f"Erro ao parar Tor: {e}")
            return False

    def check_tor_status(self):
        try:
            # Configura o proxy para usar o Tor
            proxies = {
                'http': f'socks5://127.0.0.1:{self.tor_port}',
                'https': f'socks5://127.0.0.1:{self.tor_port}'
            }
            
            # Tenta acessar um site para verificar se o Tor está funcionando
            response = requests.get('http://check.torproject.org', proxies=proxies, timeout=30)
            return 'Congratulations' in response.text
        except:
            return False

    def renew_connection(self):
        try:
            with Controller.from_port(port=self.control_port) as controller:
                controller.authenticate(password=self.tor_password)
                controller.signal(Signal.NEWNYM)
            return True
        except Exception as e:
            print(f"Erro ao renovar conexão Tor: {e}")
            return False

    def _hash_password(self, password):
        # Comando para gerar hash da senha
        process = subprocess.Popen([
            'tor', '--hash-password', password
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        stdout, stderr = process.communicate()
        if process.returncode == 0:
            return stdout.decode().strip()
        else:
            raise Exception(f"Erro ao gerar hash da senha: {stderr.decode()}")
