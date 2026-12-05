# ERP Loja — versão ampliada

Aplicação local para uma loja online. O sistema roda no próprio computador Windows e não depende de nuvem. Backend: Python/FastAPI + SQLAlchemy + SQLite. Frontend: React + TypeScript + Vite.

## Prévia do sistema

![Navegação pelo ERP: login, painel com gráficos Dia/Mês/Ano, produtos, vendas e metas](docs/media/demo.gif)

| Visão geral | Metas mensais |
| --- | --- |
| ![Painel com faturamento e vendas por período](docs/media/dashboard.png) | ![Metas de vendas com progresso do mês](docs/media/metas.png) |

| Produtos | Vendas |
| --- | --- |
| ![Cadastro e listagem de produtos](docs/media/produtos.png) | ![Lançamento manual de venda](docs/media/vendas.png) |

| Login personalizado | No celular (390 px) |
| --- | --- |
| ![Tela de login com a identidade da loja](docs/media/login.png) | ![Interface responsiva em celular](docs/media/mobile.png) |

## Módulos incluídos

- **Visão geral:** vendas do dia, saldo realizado, contas a pagar/receber, produtos ativos, alertas de estoque mínimo e gráfico de faturamento e quantidade de vendas por dia (últimos 30 dias), mês (últimos 12 meses) ou ano (últimos 5 anos).
- **Produtos:** SKU, categoria, custo, preço de venda, estoque inicial e mínimo.
- **Clientes e fornecedores:** cadastro de identificação, contato e endereço.
- **Vendas:** lançamento manual com produto, quantidade, cliente opcional, desconto e forma de pagamento. Ao concluir, baixa o estoque e cria uma receita recebida.
- **Compras:** lançamento de entrada de mercadoria com fornecedor opcional e custo unitário. Atualiza o estoque e cria uma despesa pendente.
- **Estoque:** entradas e saídas avulsas com motivo e histórico. Não permite saída acima do saldo disponível.
- **Financeiro:** receitas e despesas, contas a pagar/receber, vencimento, situação, baixa de pagamento/recebimento e separação de taxas de pagamento.
- **Relatórios:** resumo financeiro, vendas do dia, saldo realizado, lucro estimado e lista de produtos no estoque mínimo.
- **Usuários:** primeiro usuário é administrador; administrador cadastra operadores.
- **Configurações:** personalização do sistema pelo administrador — nome exibido, cor principal e ícone (PNG, JPG, WEBP ou SVG até 1 MB, usado também como favicon).
- **Backup:** cópias locais automáticas do banco a cada 12 horas (00:00 e 12:00) e geração manual, salvas em `backend/data/backups` com retenção das 30 mais recentes.

## Requisitos

- Windows 10 ou 11, 64 bits
- Python 3.11
- Node.js 20 LTS (ou superior compatível)

## Instalação e execução

1. Extraia a pasta `erp-loja` para um local permanente, por exemplo `C:\ERP-Loja`.
2. Instale Python 3.11 e Node.js 20, marcando a opção de adicionar Python ao PATH.
3. Dê duplo clique em `iniciar.bat`.
4. Aguarde a instalação automática das dependências e a abertura do navegador em `http://localhost:5173`.
5. No primeiro acesso, crie o usuário administrador. Depois, entre com o e-mail e senha cadastrados.

Mantenha as duas janelas de terminal abertas enquanto estiver usando o ERP.

## Acesso pela rede local (computadores e celulares)

A interface do sistema fica disponível para toda a rede local e encaminha as chamadas de API (`/api`) para o backend no mesmo computador. Assim, qualquer dispositivo na mesma rede abre o ERP pelo endereço do computador servidor:

1. Inicie o sistema no computador servidor com `iniciar.bat`. O script mostra os endereços de acesso.
2. Em outro computador, celular ou tablet conectado à mesma rede, abra `http://IP-DO-SERVIDOR:5173` (por exemplo `http://192.168.0.10:5173`).
3. Na primeira execução, o Windows pode pedir permissão de firewall para o Node.js — permita em redes privadas. Se preferir, libere manualmente a porta 5173 para a rede privada.
4. O backend (porta 8000) continua acessível apenas pelo próprio computador; o acesso externo entra somente pela porta 5173.

### DNS personalizado (ex.: portalizzabrands.local.com)

O sistema já aceita esse hostname; falta apenas fazer a rede resolver o nome para o IP do servidor:

- **Computadores (Windows/macOS/Linux):** adicione uma linha no arquivo `hosts` com o IP do servidor. No Windows, edite `C:\Windows\System32\drivers\etc\hosts` com o Bloco de Notas aberto como administrador:
  `192.168.0.10 portalizzabrands.local.com`
- **Celulares e tablets:** configure o DNS local/hosts do roteador (opções como "DNS local", "Hostnames" ou "Static DNS") apontando `portalizzabrands.local.com` para o IP do servidor. Android e iOS não permitem editar o arquivo hosts sem root/jailbreak, então use o IP ou o DNS do roteador.
- Reserve um IP fixo para o servidor (reserva DHCP no roteador) para o nome continuar funcionando após reinicializações.

O domínio `.local.com` não pertence a este projeto; dentro da rede local, o registro no hosts/roteador tem prioridade sobre a internet.

**Segurança:** qualquer dispositivo da rede que tenha o endereço consegue abrir a tela de login. Use senhas fortes e não redirecione essas portas para a internet.

## Banco de dados e backup

O banco fica em `backend/data/erp.db`.

### Rotina automatizada (a cada 12 horas)

Enquanto o ERP estiver em execução, o backend executa um backup do banco todos os dias às **00:00 e 12:00** (horário do computador). Se o sistema for iniciado após mais de 12 horas sem backup, uma cópia é gerada imediatamente na inicialização. Falhas são registradas no log do backend e não interrompem o sistema.

- Destino: `backend/data/backups/backup-erp-AAAA-MM-DD-HHMMSS.db`.
- Retenção: são mantidas as 30 cópias mais recentes (≈ 15 dias); as antigas são removidas automaticamente.
- Cópia consistente: usa a API de backup do SQLite, podendo rodar com o sistema em uso.
- O botão **Gerar backup do banco** cria uma cópia imediata na mesma pasta.
- Opcional (via variável de ambiente): `ERP_BACKUP_INTERVAL_HOURS` (padrão 12), `ERP_BACKUP_KEEP` (padrão 30), `ERP_BACKUP_DIR` (outra pasta) e `ERP_BACKUP_DISABLED=1` (desativa a rotina).

### Restauração

1. Feche o ERP.
2. Copie o arquivo desejado de `backend/data/backups/` sobre `backend/data/erp.db` (substituindo o atual).
3. Inicie o ERP novamente com `iniciar.bat`.

Recomenda-se copiar periodicamente os backups para outro disco ou pendrive.

## API

Com o backend em execução, a documentação interativa fica em `http://127.0.0.1:8000/docs`.

Principais rotas: `/api/auth`, `/api/products`, `/api/customers`, `/api/suppliers`, `/api/sales`, `/api/purchases`, `/api/stock`, `/api/finance`, `/api/reports`, `/api/settings`.

Séries do gráfico: `GET /api/reports/sales-series?period=day|month|year` retorna os períodos preenchidos com zero e os totais de quantidade e faturamento de cada um.

## Regras e limites desta versão

- Vendas são manuais; não há integração com marketplace, gateway de pagamento, emissão fiscal ou transportadora.
- Cada venda é registrada como recebida no meio de pagamento selecionado. A compra entra como despesa pendente e pode ser baixada no Financeiro.
- Uma venda ou compra concluída não tem cancelamento/estorno pela interface nesta versão. Faça conferência antes de salvar.
- O cadastro de produtos nesta tela registra o saldo inicial; depois disso, prefira o módulo Estoque para ajustes.
- Valores monetários são armazenados em SQLite como números decimais de ponto flutuante nesta versão. Para contabilidade/fiscal, concilie os valores com seu sistema contábil e valide com profissional habilitado.
- O sistema é uma base operacional local, não substitui ERP fiscal/contábil certificado. Antes de usar em produção, faça testes com cópias do banco e rotina de backup.

## Testes automatizados

A suíte cobre autenticação, produtos, clientes/fornecedores, estoque, vendas, compras, financeiro, relatórios, configurações e backup. Os testes usam um banco SQLite temporário e não alteram `backend/data/erp.db`.

```bat
cd backend
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```

## Desenvolvimento assistido por IA (Skills)

O projeto inclui skills em `.qoder/skills/` para que qualquer assistente de IA (inclusive modelos menores) implemente funcionalidades seguindo os padrões existentes, com pouco consumo de contexto:

| Skill | Quando é acionada |
|---|---|
| `erp-backend-feature` | criar/alterar endpoints, modelos, schemas, regras de negócio, relatórios e testes de backend |
| `erp-frontend-feature` | criar/alterar telas, abas, formulários, tabelas, gráficos, tema e layout responsivo |
| `erp-verify` | rodar testes/typecheck, validar mudanças e diagnosticar erros (portas, banco, hosts) |

Comando único de verificação:

```bat
bash .qoder/skills/erp-verify/scripts/check.sh
```

As skills carregam os templates de código completos em `references/` somente quando necessários, mantendo o uso de contexto baixo.

## Segurança

Use senha forte, mantenha o Windows atualizado e não compartilhe a pasta do banco. O acesso fica restrito à rede local: não redirecione as portas 5173/8000 para a internet. Usuários operadores não podem cadastrar novos usuários.
