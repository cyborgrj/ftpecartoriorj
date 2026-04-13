# ☁️ FTP e-CartórioRJ

![Python](https://img.shields.io/badge/Python-3.12+-blue.svg?logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt-green.svg?logo=qt&logoColor=white)
![Status](https://img.shields.io/badge/Status-Conclu%C3%ADdo-success.svg)
![License](https://img.shields.io/badge/Licen%C3%A7a-Uso_Interno-red.svg)

Um sistema desktop desenvolvido para automatizar, validar e garantir a segurança no envio diário de remessas (pares de arquivos PDF e XML) para os servidores FTP do e-CartórioRJ.

## 🎯 O Problema que Resolvemos
O envio manual de arquivos de remessa para os servidores do tribunal é um processo suscetível a erros humanos (como esquecer de enviar o XML correspondente a um PDF) e quedas de conexão. 

Este software atua como um inspetor e um agente de transporte seguro: ele varre a pasta local selecionada, garante que **todos os PDFs possuem seu par XML correspondente**, bloqueia o envio caso existam arquivos "órfãos" e realiza o upload utilizando criptografia de ponta a ponta (FTPES).

## ✨ Principais Funcionalidades

* **✅ Validação Inteligente (Pares PDF+XML):** O sistema só permite o envio se a integridade da remessa estiver 100% correta.
* **🔒 Conexão FTP Segura (FTPES):** Utiliza TLS com *SSL Session Reuse* nativo para contornar bloqueios de firewalls rigorosos e garantir a segurança do túnel de dados.
* **🖥️ Interface Gráfica Moderna:** Construída com **PySide6 (Qt)**, oferecendo uma experiência fluida, limpa e responsiva.
* **⚙️ Configuração Self-Healing:** O app não depende de arquivos locais na pasta de instalação. Ele gera e gerencia automaticamente seu próprio `appSettings.json` na pasta oculta `AppData\Local` do usuário.
* **🚀 Processamento Assíncrono:** Utilização de `QThread` para garantir que a interface não congele durante uploads pesados, fornecendo feedback em tempo real via barra de progresso.

## 🚀 Como instalar e usar (Usuário Final)

O aplicativo foi empacotado para Windows utilizando o Inno Setup. 
1. Baixe o executável `Instalador_FTP_Cartorio.exe` (disponível na rede interna).
2. Siga o assistente de instalação (Next > Next > Install).
3. Abra o programa pelo atalho na Área de Trabalho.
4. Preencha suas credenciais de FTP (Usuário e Senha) e o caminho da pasta raiz do MAS.
5. Selecione a data desejada, clique em **Listar Arquivos** e depois em **Enviar**.

## 💻 Como rodar o código-fonte (Desenvolvedores)

Se você deseja clonar este repositório e rodar o projeto localmente:

**1. Clone o repositório e acesse a pasta:**
```bash
git clone [https://github.com/SEU_USUARIO/ftpecartoriorj.git](https://github.com/SEU_USUARIO/ftpecartoriorj.git)
cd ftpecartoriorj