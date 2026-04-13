import os
import json
from pathlib import Path


class ConfigManager:
    def __init__(self):
        # 1. Encontra a pasta AppData\Local do usuário logado
        appdata_local = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))

        # 2. Define os caminhos completos
        self.pasta_config = Path(appdata_local) / "FTPeCartorioRJ"
        self.arquivo_config = self.pasta_config / "appSettings.json"

        # 3. Configuração padrão (nossa base de segurança)
        self.config_padrao = {
            "FtpSettings": {
                "Host": "ftp.e-cartoriorj.com.br",
                "User": "",
                "Pass": "",
                "CaminhoBase": "",  # O 'r' antes da string cuida das barras invertidas
            }
        }

    def carregar_configuracoes(self):
        """Lê o arquivo JSON. Se não existir, cria com os padrões."""
        try:
            # Se a pasta não existe, cria silenciosamente
            self.pasta_config.mkdir(parents=True, exist_ok=True)

            if self.arquivo_config.exists():
                # Lê o arquivo
                with open(self.arquivo_config, "r", encoding="utf-8") as f:
                    config = json.load(f)
                    return config
            else:
                # Arquivo não existe, salva o padrão e retorna ele
                self.salvar_configuracoes(self.config_padrao)
                return self.config_padrao

        except Exception as e:
            print(f"Erro ao carregar configurações: {e}")
            return self.config_padrao

    def salvar_configuracoes(self, novos_dados):
        """Salva o dicionário no formato JSON formatado."""
        try:
            self.pasta_config.mkdir(parents=True, exist_ok=True)

            with open(self.arquivo_config, "w", encoding="utf-8") as f:
                # indent=4 deixa o JSON bonito e legível, como o WriteIndented do C#
                json.dump(novos_dados, f, indent=4, ensure_ascii=False)

        except Exception as e:
            print(f"Erro ao salvar configurações: {e}")


# Teste rápido para ver se está funcionando:
if __name__ == "__main__":
    gerenciador = ConfigManager()
    config = gerenciador.carregar_configuracoes()
    print("Configurações carregadas do AppData:")
    print(json.dumps(config, indent=4))
