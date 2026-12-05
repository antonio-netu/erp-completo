const API = import.meta.env.VITE_API_URL || '/api';
export function getToken(){ return localStorage.getItem('erp_token'); }
export function setToken(token:string){ localStorage.setItem('erp_token', token); }
export function clearToken(){ localStorage.removeItem('erp_token'); }
export function assetUrl(path:string){ return API.replace(/\/$/,'') + path; }
export async function request(path:string, options:RequestInit = {}){
  const token = getToken();
  const isForm = options.body instanceof FormData;
  const headers:Record<string,string> = {...(isForm?{}:{'Content-Type':'application/json'}), ...(options.headers as Record<string,string> || {})};
  if(token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(`${API}${path}`, {...options, headers});
  const body = await response.json().catch(()=>({}));
  if(!response.ok) throw new Error(body.detail || 'Não foi possível concluir a operação.');
  return body;
}
