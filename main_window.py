import sys
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QCalendarWidget,
    QPushButton,
    QLineEdit,
    QListWidget,
    QProgressBar,
    QMessageBox,
    QFileDialog,
    QListWidgetItem,
)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QColor

from pathlib import Path

# Importamos o gerenciador que criamos no Passo 1
from config_manager import ConfigManager

import ftplib
import ssl


class FTP_TLS_SessionReuse(ftplib.FTP_TLS):
    """
    Conserta o bug nativo do Python forçando a reutilização
    da sessão SSL/TLS no túnel de dados.
    """

    def ntransfercmd(self, cmd, rest=None):
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        if self._prot_p:
            conn = self.context.wrap_socket(
                conn,
                server_hostname=self.host,
                session=self.sock.session,  # AQUI ESTÁ A MÁGICA! O "crachá" é repassado.
            )
        return conn, size


class WorkerFTP(QThread):
    # Sinais para conversar com a tela principal
    sinal_progresso = Signal(int)
    sinal_concluido = Signal(int)
    sinal_erro = Signal(str)

    def __init__(self, host, user, passwd, lista_arquivos):
        super().__init__()
        self.host = host
        self.user = user
        self.passwd = passwd
        self.lista_arquivos = lista_arquivos

    def run(self):
        """Este método roda em segundo plano quando damos start()"""
        try:
            ftp = FTP_TLS_SessionReuse()
            ftp.connect(self.host, 21, timeout=15)
            ftp.login(self.user, self.passwd)

            ftp.prot_p()

            ftp.set_pasv(True)

            arquivos_enviados = 0

            for i, caminho_arquivo in enumerate(self.lista_arquivos):
                nome_arquivo = caminho_arquivo.name

                with open(caminho_arquivo, "rb") as arquivo_fisico:
                    ftp.storbinary(f"STOR {nome_arquivo}", arquivo_fisico)

                self.sinal_progresso.emit(i)

            ftp.quit()

            # Enviar o emit de conclusão com o tamanho da lista de arquivos concluídos...
            self.sinal_concluido.emit(len(self.lista_arquivos))

        except Exception as e:
            self.sinal_erro.emit(str(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "Envio de Arquivos para o E-CartórioRJ - Eduardo Rossini (2026)"
        )
        self.resize(1000, 600)  # Tamanho inicial bacana

        # Instancia nosso gerenciador de configurações
        self.config_manager = ConfigManager()
        self.config = self.config_manager.carregar_configuracoes()

        self.arquivos_para_envio = []

        self.setup_ui()
        self.preencher_configuracoes()

    def setup_ui(self):
        # Widget principal e layout base (Horizontal para dividir em duas colunas)
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(24)

        # ==========================================
        # COLUNA ESQUERDA (Calendário e Configs)
        # ==========================================
        left_layout = QVBoxLayout()
        left_layout.setSpacing(16)

        left_layout.addWidget(QLabel("<b>Escolha a data:</b>"))

        self.calendario = QCalendarWidget()
        self.calendario.setGridVisible(True)
        left_layout.addWidget(self.calendario)

        self.btn_listar = QPushButton("Listar Arquivos")
        self.btn_listar.setMinimumHeight(40)
        left_layout.addWidget(self.btn_listar)

        self.btn_enviar = QPushButton("Enviar Arquivos")
        self.btn_enviar.setMinimumHeight(40)
        self.btn_enviar.setEnabled(False)  # Começa desabilitado
        left_layout.addWidget(self.btn_enviar)

        left_layout.addWidget(QLabel("<b>Configurações:</b>"))

        self.input_host = QLineEdit()
        self.input_host.setPlaceholderText("Endereço do servidor FTP")
        left_layout.addWidget(self.input_host)

        self.input_user = QLineEdit()
        self.input_user.setPlaceholderText("Nome de usuário")
        left_layout.addWidget(self.input_user)

        # Layout horizontal para agrupar a senha e o botão do olho
        pass_layout = QHBoxLayout()
        pass_layout.setSpacing(4)  # Deixa o botão grudadinho no campo

        self.input_pass = QLineEdit()
        self.input_pass.setPlaceholderText("Senha")
        self.input_pass.setEchoMode(QLineEdit.EchoMode.Password)  # Começa oculto
        pass_layout.addWidget(self.input_pass)

        self.btn_ver_senha = QPushButton("👁️")
        self.btn_ver_senha.setFixedWidth(40)
        self.btn_ver_senha.setCheckable(
            True
        )  # Faz o botão funcionar como um interruptor (liga/desliga)
        # Tira a borda padrão para parecer um botão flat, opcional mas fica mais bonito
        self.btn_ver_senha.setStyleSheet(
            "QPushButton { border: 1px solid #ccc; border-radius: 4px; } QPushButton:checked { background-color: #ddd; }"
        )
        pass_layout.addWidget(self.btn_ver_senha)

        # Adiciona esse bloquinho na coluna da esquerda
        left_layout.addLayout(pass_layout)

        self.btn_salvar = QPushButton("Salvar Configurações")
        self.btn_salvar.setMinimumHeight(40)
        left_layout.addWidget(self.btn_salvar)

        # Empurra tudo para cima
        left_layout.addStretch()

        # ==========================================
        # COLUNA DIREITA (Lista, Progresso e Pasta)
        # ==========================================
        right_layout = QVBoxLayout()
        right_layout.setSpacing(16)

        self.lst_arquivos = QListWidget()
        right_layout.addWidget(
            self.lst_arquivos, stretch=1
        )  # stretch=1 faz ele ocupar o espaço que sobrar

        self.progress_envio = QProgressBar()
        self.progress_envio.setValue(0)
        right_layout.addWidget(self.progress_envio)

        # Layout horizontal para o caminho MAS e botão de abrir pasta
        path_layout = QHBoxLayout()
        self.input_caminho_mas = QLineEdit()
        self.input_caminho_mas.setPlaceholderText(
            "Caminho da pasta no MAS com o par PDF + XML"
        )
        path_layout.addWidget(self.input_caminho_mas)

        self.btn_abrir_pasta = QPushButton("...")
        self.btn_abrir_pasta.setFixedWidth(40)
        path_layout.addWidget(self.btn_abrir_pasta)

        right_layout.addLayout(path_layout)

        # Adiciona as duas colunas ao layout principal
        # A coluna direita ganha stretch=1 para ficar mais larga que a do calendário
        main_layout.addLayout(left_layout)
        main_layout.addLayout(right_layout, stretch=1)

        # ==========================================
        # CONEXÃO DOS SINAIS (Eventos de Clique)
        # ==========================================
        self.btn_salvar.clicked.connect(self.acao_salvar)
        self.btn_abrir_pasta.clicked.connect(self.acao_abrir_pasta)
        self.btn_listar.clicked.connect(self.acao_listar)
        self.btn_enviar.clicked.connect(self.acao_enviar)

        self.btn_ver_senha.toggled.connect(self.alternar_senha)

    def alternar_senha(self, checado):
        """Alterna a visibilidade da senha dependendo do estado do botão"""
        if checado:
            # Mostra o texto normal
            self.input_pass.setEchoMode(QLineEdit.EchoMode.Normal)
        else:
            # Coloca as bolinhas de volta
            self.input_pass.setEchoMode(QLineEdit.EchoMode.Password)

    def preencher_configuracoes(self):
        """Preenche os QLineEdits com os dados carregados do JSON"""
        ftp_settings = self.config.get("FtpSettings", {})
        self.input_host.setText(ftp_settings.get("Host", ""))
        self.input_user.setText(ftp_settings.get("User", ""))
        self.input_pass.setText(ftp_settings.get("Pass", ""))
        self.input_caminho_mas.setText(ftp_settings.get("CaminhoBase", ""))

    def acao_salvar(self):
        # Atualiza o dicionário com o que está na tela
        self.config["FtpSettings"]["Host"] = self.input_host.text()
        self.config["FtpSettings"]["User"] = self.input_user.text()
        self.config["FtpSettings"]["Pass"] = self.input_pass.text()
        self.config["FtpSettings"]["CaminhoBase"] = self.input_caminho_mas.text()

        # Manda salvar
        self.config_manager.salvar_configuracoes(self.config)

        QMessageBox.information(self, "Sucesso", "Configurações salvas com sucesso!")

    def acao_abrir_pasta(self):
        pasta_selecionada = QFileDialog.getExistingDirectory(
            self, "Selecione a pasta MAS"
        )
        if pasta_selecionada:
            # O Qt retorna o caminho com barras normais '/', o os.path.normpath converte para as barras do Windows '\'
            import os

            caminho_windows = os.path.normpath(pasta_selecionada)
            self.input_caminho_mas.setText(caminho_windows)

    def acao_listar(self):
        # Limpa a lista atual da tela e preenche com a lista da data selecionada
        self.lst_arquivos.clear()
        self.arquivos_para_envio.clear()
        self.btn_enviar.setEnabled(False)
        self.progress_envio.setValue(
            0
        )  # Reseta a barra de progresso caso tenha avançado

        data_atual = self.calendario.selectedDate().toString("yyyy_MM_dd")
        caminho_base = self.input_caminho_mas.text()

        if not caminho_base:
            QMessageBox.warning(
                self, "Atenção", "O caminho da pasta MAS não pode estar vazio."
            )
            return

        pasta_trabalho = Path(caminho_base) / data_atual

        if not pasta_trabalho.exists() or not pasta_trabalho.is_dir():
            QMessageBox.warning(
                self,
                "Pasta não encontrada",
                f"A pasta do dia {data_atual} não existe no caminho especificado.\n"
                + "Verifique se o computador remoto está ligado!",
            )
            return

        arquivos_pdf = list(pasta_trabalho.glob("*.pdf"))

        if not arquivos_pdf:
            QMessageBox.information(
                self, "Pasta vazia!", "Não há PDFs nesta data informada."
            )
            return

        pdfs_sem_par = []
        numero_item = 1

        # Cores para alternar o fundo da UI (RGBA: Vermelho, Verde, Azul, Transparente)
        cor_clara = QColor(0, 0, 0, 0)
        cor_escura = QColor(128, 128, 128, 30)

        msg_arquivos_sem_par = ""
        for pdf_path in arquivos_pdf:
            sp = 0
            nome_base = (
                pdf_path.stem
            )  # .stem pega o nome sem a extensão (ex.: 0735_15204562465)
            nome_xml_esperado = f"{nome_base}_Protocolo.xml"
            xml_path = pasta_trabalho / nome_xml_esperado

            if xml_path.exists():
                cor_atual = cor_clara if numero_item % 2 != 0 else cor_escura

                # Cria o visual do item 1 do par (O arquivo PDF)
                item_pdf = QListWidgetItem(f"{numero_item:02d} - {pdf_path.name}")
                item_pdf.setBackground(cor_atual)
                self.lst_arquivos.addItem(item_pdf)

                # Cria o visual do item 2 do par (O arquivo XML)
                item_xml = QListWidgetItem(f"{numero_item:02d} - {nome_xml_esperado}")
                item_xml.setBackground(cor_atual)
                self.lst_arquivos.addItem(item_xml)

                # Salva na lista do backend para usarmos no FTP depois
                self.arquivos_para_envio.append(pdf_path)
                self.arquivos_para_envio.append(xml_path)

                numero_item += 1

            else:
                sp += 1
                pdfs_sem_par.append(pdf_path.name)
                lista_arquivos_sem_par += f"{sp:02d} - {pdf_path.name}\n"

        if pdfs_sem_par:
            self.lst_arquivos.clear()
            self.arquivos_para_envio.clear()

            mensagem_erro = f"Foram encontrados {len(pdfs_sem_par)} PDFs sem o par XML correspondente:\n\n {lista_arquivos_sem_par} \nNão será possível enviar, favor verificar e listar novamente."
            QMessageBox.critical(self, "Arquivos incompletos", mensagem_erro)
            return

        if self.lst_arquivos.count() > 0:
            self.btn_enviar.setEnabled(True)

    def acao_enviar(self):
        self.btn_enviar.setEnabled(False)
        self.btn_enviar.setEnabled(False)
        self.progress_envio.setValue(0)
        self.progress_envio.setMaximum(len(self.arquivos_para_envio))

        host = self.input_host.text()
        user = self.input_user.text()
        passwd = self.input_pass.text()

        self.thread_ftp = WorkerFTP(
            host=host, user=user, passwd=passwd, lista_arquivos=self.arquivos_para_envio
        )

        self.thread_ftp.sinal_progresso.connect(self.atualizar_progresso)
        self.thread_ftp.sinal_concluido.connect(self.envio_concluido)
        self.thread_ftp.sinal_erro.connect(self.envio_com_erro)

        self.thread_ftp.start()

    # --- Funções de apoio que recebem os chamados da Thread ---

    def atualizar_progresso(self, indice):
        self.progress_envio.setValue(indice + 1)

        item = self.lst_arquivos.item(indice)

        if item:
            texto_atual = item.text()
            item.setText(f"{texto_atual} ✅ OK")

            item.setForeground(QColor("green"))

            self.lst_arquivos.scrollToItem(item)

    def envio_concluido(self, quantidade):
        QMessageBox.information(
            self,
            "Concluído",
            f"Sucesso! Foram enviados {quantidade} arquivos para o servidor.",
        )

        # Limpa tudo para o próximo uso
        self.lst_arquivos.clear()
        self.arquivos_para_envio.clear()
        self.btn_enviar.setEnabled(False)
        self.btn_listar.setEnabled(True)

    def envio_com_erro(self, erro_msg):
        QMessageBox.critical(
            self,
            "Erro no envio",
            f"Não foi possível completar o envio.\nDetalhe: {erro_msg}",
        )
        self.btn_enviar.setEnabled(True)
        self.btn_listar.setEnabled(True)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Opcional: Define um estilo mais moderno (Fusion é bem limpo)
    app.setStyle("Fusion")

    window = MainWindow()
    window.show()
    sys.exit(app.exec())
