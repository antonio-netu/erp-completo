# Padrões do frontend (copie e adapte)

## 1. Nova aba completa — exemplo "Metas" (backend: `GET/POST /api/goals`)

### 1.1 Nav (array `nav` no topo do App.tsx)

```ts
const nav=[['dashboard','Visão geral'],['products','Produtos'],/* ...existente... */['goals','Metas'],['users','Usuários'],['settings','Configurações']];
```

### 1.2 `load()` — buscar dados da aba

```ts
if(tab==='goals')setRows(await request('/goals'));
```

### 1.3 `submit()` — enviar formulário

```ts
if(tab==='goals')await request('/goals',{method:'POST',body:JSON.stringify({name:form.name,target_amount:Number(form.target_amount||0),period:form.period||'month'})});
```

### 1.4 Render da aba (junto das outras `{tab==='...'&&...}`)

```jsx
{tab==='goals'&&<>
  {panel(<>
    {input('Nome da meta','name','text',true)}
    {input('Valor alvo (R$)','target_amount','number',true)}
    <label>Período
      <select value={form.period||'month'} onChange={e=>field('period',e.target.value)}>
        <option value="month">Mensal</option>
        <option value="year">Anual</option>
      </select>
    </label>
  </>)}
  {table([
    ['Meta','name'],
    ['Valor alvo','target_amount',r=>money(r.target_amount)],
    ['Período','period',r=>r.period==='month'?'Mensal':'Anual'],
  ])}
</>}
```

### 1.5 Aba somente para admin

O sidebar filtra: `nav.filter(x=>(x[0]!=='users'&&x[0]!=='settings')||user.role==='admin')`. Para uma nova aba admin, acrescente o id na condição.

## 2. Helpers existentes (não reimplemente)

| Helper | Assinatura | Uso |
|---|---|---|
| `input(label,key,type?,required?)` | campo de texto/número | `<input>` ligado a `form[key]` |
| `select(label,key,opts,valueKey?,labelKey?,required?)` | `<select>` | opções vêm de `products`/`customers`/`suppliers` |
| `panel(children)` | `<form className="panel formgrid">` | já inclui botão "Salvar registro" e `onSubmit={submit}` |
| `table(cols)` | `[['Título','campo',render?],...]` | painel com tabela e estado vazio |
| `field(key,value)` | atualiza `form` | `onChange` de campos fora dos helpers |
| `money(v)` / `date(v)` | formatação pt-BR | valores monetários e datas UTC |

Estado global disponível no componente: `form`, `setForm`, `cart`, `setCart`, `rows`, `products`, `customers`, `suppliers`, `stats`, `msg`, `err`, `busy`, `brand`, `tab`, `user`.

## 3. Classes CSS principais (style.css)

| Classe | Efeito |
|---|---|
| `.panel` | cartão branco com borda/sombra |
| `.panelhead` | cabeçalho de painel em linha (título + ações) — usado no gráfico |
| `.formgrid` | grid de formulário (3 col desktop, 2 ≤900px, 1 ≤620px) |
| `.tablewrap` | rolagem horizontal de tabela no celular |
| `.cards` / `.cards.compact` | grid de métricas (3 col desktop, 2 ≤900px, 2 ≤620px, 1 ≤430px) |
| `.metric` | cartão de indicador (span + strong) |
| `.seg` | grupo de botões segmentados (ex.: Dia/Mês/Ano) |
| `.secondary` | botão claro com cor da marca |
| `.mini` / `.mini.danger` | botão pequeno / ação destrutiva |
| `.error` / `.success` / `.muted` | feedback e texto auxiliar |
| `.brandmark` / `.brandimg` / `.iconview` | logo do sistema (tema) |
| `.cartbox` | lista de itens do carrinho em vendas/compras |
| `.menu-toggle` / `.nav-backdrop` / `.sidebar.open` | gaveta do menu no celular |

## 4. Breakpoints (fim do style.css)

| Largura | Comportamento |
|---|---|
| ≤900px | sidebar vira gaveta (`☰`), conteúdo ocupa 100%, forms 2 col, cards 2 col |
| ≤620px | forms 1 col, inputs 16px (evita zoom no iOS), header/menor, footer em coluna |
| ≤430px | cards em 1 coluna |

Novas regras responsivas devem ser adicionadas **no fim** do arquivo para sobrescrever as existentes.

## 5. Gráfico (recharts)

```jsx
<div className="panel">
  <div className="panelhead">
    <h3>Faturamento e vendas</h3>
    <div className="seg">{...botões Dia/Mês/Ano...}</div>
  </div>
  <SalesChart data={series} period={chartPeriod} color={brand.primary_color||'#2459d3'}/>
</div>
```

- Dados: `request('/reports/sales-series?period='+chartPeriod)` retorna `buckets: [{label,count,total}]`.
- `SalesChart` já é responsivo (`ResponsiveContainer`, altura 300) e usa dois eixos (R$ e quantidade).

## 6. Tema / branding

- `applyBrand(b)` aplica `--brand`, `document.title` e favicon.
- Upload de ícone: `request('/settings/icon',{method:'POST',body:FormData})`; exibição com `assetUrl(brand.icon_url)`.
- Configurações só aparecem para `user.role==='admin'`.

## 7. Checagem rápida antes de finalizar

- [ ] `npm run build` ou `npx tsc -b` sem erros.
- [ ] Aba adicionada ao `nav` e ao `load()`/`submit()` quando necessário.
- [ ] Tabela dentro de `.tablewrap`; formulário usando `formgrid`.
- [ ] Chamadas somente via `request()`.
- [ ] Testado em 390px e 768px (gaveta, cards, formulário).
