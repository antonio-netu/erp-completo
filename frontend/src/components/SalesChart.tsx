import {Bar, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis} from 'recharts';

export type SalesBucket={label:string;count:number;total:number};

const brl=(v:number)=>new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL',maximumFractionDigits:0}).format(Number(v||0));
const shortLabel=(label:string,period:string)=>period==='day'?`${label.slice(8,10)}/${label.slice(5,7)}`:period==='month'?`${label.slice(5,7)}/${label.slice(0,4)}`:label;

export default function SalesChart({data,period,color}:{data:SalesBucket[];period:string;color:string}){
  return <ResponsiveContainer width="100%" height={300}>
    <ComposedChart data={data} margin={{top:10,right:8,left:8,bottom:0}}>
      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e7ebf2"/>
      <XAxis dataKey="label" tickFormatter={(label:string)=>shortLabel(label,period)} fontSize={11} tickMargin={8} interval="preserveStartEnd"/>
      <YAxis yAxisId="money" fontSize={11} tickFormatter={(value:number)=>brl(value)} width={86}/>
      <YAxis yAxisId="count" orientation="right" fontSize={11} allowDecimals={false} width={36}/>
      <Tooltip formatter={(value:any,name:any)=>name==='Faturamento'?[brl(Number(value)),name]:[`${value} venda(s)`,name]} labelFormatter={(label:any)=>shortLabel(String(label),period)}/>
      <Legend/>
      <Bar yAxisId="money" dataKey="total" name="Faturamento" fill={color} radius={[6,6,0,0]} maxBarSize={38}/>
      <Line yAxisId="count" type="monotone" dataKey="count" name="Vendas" stroke="#f59e0b" strokeWidth={2} dot={false}/>
    </ComposedChart>
  </ResponsiveContainer>;
}
