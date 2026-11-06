# Painel de apresentação (segurança e privacidade)

Complementa o `security_scanner/` do repositório: é um analisador independente, sem dependências,
que gera um painel HTML com linguagem simples para o público do congresso. Os dois podem ser
unificados depois (o painel passaria a ler o JSON do scanner).

Lê um repositório (docker-compose, workflows do n8n e scripts Python) e gera um painel
em HTML, pensado para apresentar a quem não é da área de cibersegurança.

## Uso

    python3 -I painel/analisador.py sample_target --saida painel/exemplo

Abra `painel/exemplo/painel.html` no navegador. O botão "Modo apresentação" mostra um achado por tela
(setas do teclado para navegar, Esc para sair).

## O que a ferramenta faz

- Não executa o projeto e não acessa a rede. Só lê arquivos.
- Cada achado traz: explicação simples, analogia, o que pode acontecer, como corrigir e onde está.
- Achados marcados como "a confirmar" dependem de algo fora do repositório (por exemplo o .env).
- E-mails e identificadores aparecem mascarados no painel.

## Limites

- O leitor de docker-compose é simples (listas de portas, ambiente e volumes).
- A busca por segredos é por padrões e não garante 100%.
- As regras cobrem docker-compose, workflow n8n e Python. Novas regras entram em `analisador.py`.
