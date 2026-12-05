---
name: erp-frontend-feature
description: Add or change screens, tabs, forms, tables, dashboard widgets, charts, branding, or responsive styles in the ERP frontend (React 18 + TypeScript + Vite in frontend/src). Use for new UI screens, new form fields, new list/table columns, dashboard cards, recharts charts, mobile/responsive fixes. Triggers (EN/PT): new tab, new screen, form field, table column, dashboard, chart, layout, responsive, mobile, styling; "nova tela", "nova aba", "campo no formulário", "coluna na tabela", "dashboard", "gráfico", "layout", "responsivo", "celular", "frontend".
---

# Frontend do ERP Loja

## Visão geral

Interface React 18 + TS em **arquivo único** `frontend/src/App.tsx`. Navegação por estado `tab` (sem router). Toda chamada usa `request()` de `src/services/api.ts` (base relativa `/api`, proxy configurado no Vite). Estilos globais em `src/style.css`; gráfico em `src/components/SalesChart.tsx` (recharts). Não há biblioteca de ícones neste frontend.

## Mapa do App.tsx (arquivo compacto, uma linha por trecho)

| Trecho | O que tem |
|---|---|
| `const nav=[...]` (início) | id e título de cada aba; abas admin filtradas no sidebar |
| `async function load()` | busca de dados conforme `tab` (um `if(tab===...)`) |
| `async function submit()` | envio de cada formulário (um `if(tab===...)` por aba) |
| `const input / select / panel / table` | helpers de formulário e tabela |
| render `{tab==='x'&&...}` | corpo de cada aba (dashboard, produtos, vendas, ...) |
| `applyBrand` | aplica `--brand`, título da página e favicon |
| `useEffect(...sales-series...)` | série do gráfico por período |

Use `grep -n "const nav="`, `grep -n "function load"`, `grep -n "function submit"` e `grep -n "const panel"` para localizar antes de editar. Não leia o arquivo inteiro: ele tem ~19 KB em poucas linhas longas.

## Fluxo para nova aba/tela

1. Adicione `['minhaAba','Meu Título']` ao array `nav`.
2. Em `load()`, adicione `if(tab==='minhaAba')setRows(await request('/minha-rota'));`.
3. Em `submit()`, adicione `if(tab==='minhaAba')await request('/minha-rota',{method:'POST',body:JSON.stringify({...})});`.
4. Renderize `{tab==='minhaAba'&&<>...</>}` junto das outras abas, usando `panel(<>{input(...)}{select(...)}</>)` para o formulário e `table([['Coluna','campo',r=>formatter(r)]])` para a listagem.
5. Se a aba for só para admin, a filtragem no sidebar já cobre `users` e `settings`; para novas abas admin, ajuste o mesmo `nav.filter(...)`.

Template completo copiável: `references/patterns.md`.

## Regras de UI

- **Tabelas** sempre dentro de `.panel .tablewrap` — o CSS já dá rolagem horizontal no celular.
- **Formulários** usam a classe `formgrid` (2 colunas até 900px, 1 coluna ≤620px).
- **Sem largura fixa grande** nem posicionamento absoluto; layout precisa funcionar em 390px, 768px e desktop.
- Botões: padrão é primário; secundário `className="secondary"`; ações pequenas `mini` (`mini danger` para remover).
- **Tema**: use `var(--brand)` ou `brand.primary_color`; nunca fixe hex da marca em componentes novos.
- **API**: sempre `request('/rota')`; nunca `fetch` direto, nunca URL `http://` fixa. Ícones/imagens do servidor via `assetUrl(path)`.
- Textos, labels e mensagens em português; dinheiro com `money(v)` e datas com `date(v)`.
- Bibliotecas permitidas: React e recharts (já instaladas). Não instale pacotes novos para tarefas simples.
- Abas de administração devem continuar ocultas para operadores.

## Verificação

- `bash .qoder/skills/erp-verify/scripts/check.sh` (pytest + `tsc`).
- Ao alterar layout, confira visualmente em ~390px (celular), ~768px (tablet) e desktop. O menu lateral vira gaveta com botão `☰` em ≤900px.

## Recursos

- `references/patterns.md` — template de aba (nav/load/submit/JSX), uso de helpers, inventário de classes CSS, breakpoints, gráfico e tema.
