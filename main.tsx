/// <reference types="vite/client" />
import React,{useState,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {Snowflake,LayoutDashboard,Gift,House,Truck,Package,Layers,CheckCircle,RefreshCw,ArrowRight} from 'lucide-react'
import './style.css'

const api=(import.meta.env.VITE_API_URL||'').replace(/\/$/,'')+'/api'
const sections=['Dashboard','Donations','Shelters','Deliveries']
const icons=[LayoutDashboard,Gift,House,Truck]
const metrics=[Gift,Package,Layers,CheckCircle]
const keys=['donated','available','allocated','delivered'] as const
type Row={id:string,name:string,time:string,quantity:number,location:string,allocated:number,delivered:number,remaining:number,destination:string,status:string}
type State={stock:Record<typeof keys[number],number>,outstanding:number,donations:Row[],shelters:Row[],deliveries:Row[]}
async function request(path='',body?:object,method='POST'){
 const res=await fetch(api+path,body?{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
 const data=await res.json()
 if(!res.ok)throw Error(typeof data.detail==='string'?data.detail:'Check your entries and try again.')
 return data
}
function App(){
 const [page,go]=useState(0),[data,set]=useState<State>(),[busy,wait]=useState(true)
 const [msg,tell]=useState(''),[error,fail]=useState(''),[site,select]=useState('')
 async function run(action?:()=>Promise<void>){
  wait(true);tell('');fail('')
  try{await action?.();set(await request())}
  catch(e){fail((e as Error).message+' • Check connection and refresh.')}
  finally{wait(false)}
 }
 useEffect(()=>{run()},[])
 function submit(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault()
  const form=e.currentTarget, values=Object.fromEntries(new FormData(form))
  const id=form.dataset.id ||= crypto.randomUUID()
  run(async()=>{
   await request('/'+sections[page].toLowerCase(),{...values,id,quantity:Number(values.quantity)})
   form.reset();delete form.dataset.id;select('');tell(['','Donation recorded','Shelter registered','Delivery allocated'][page])
  })
 }
 const chosen=data?.shelters.find(s=>s.id===site)
 function table(i:number){
  const rows=[[],data.donations,data.shelters,data.deliveries][i]
  const heads=[[],['Collection centre','Recorded','Blankets'],['Shelter','Required','Allocated','Delivered','Remaining'],['Shelter','Volunteer','Blankets','Status','Next step']][i]
  return <section className="panel overflow-hidden min-w-0">
   <h2 className="flex justify-between items-center">{page?['','Donation history','All shelters','Delivery history'][i]:'Recent '+sections[i].toLowerCase()}
    {!page&&<button className="link" onClick={()=>go(i)}>View all <ArrowRight size={15}/></button>}</h2>
   {!rows.length?<p className="p-6">No {sections[i].toLowerCase()} yet.</p>:
   <div className="overflow-x-auto"><table><thead><tr>{heads.map(h=><th key={h}>{h}</th>)}</tr></thead>
   <tbody>{rows.slice(0,page?undefined:5).map(r=><tr key={r.id}>
   <td><strong>{r.destination||r.name}</strong><small>{r.location|| (i===3?new Date(r.time).toLocaleString():null)}</small></td>
   {i===1&&<td>{new Date(r.time).toLocaleString()}</td>}
   {i===3&&<td>{r.name}</td>}
   <td>{r.quantity}</td>
   {i===2&&<><td>{r.allocated}</td><td>{r.delivered}</td><td><b>{r.remaining}</b></td></>}
   {i===3&&<><td><span className={'badge '+r.status.split(' ')[0]}>{r.status}</span></td><td>
    {r.status==='Delivered'?<CheckCircle color="#26846e" size={18}/>:<button disabled={busy} className="link" onClick={()=>run(async()=>{
     await request('/deliveries/'+r.id,{status:r.status==='Allocated'?'In Transit':'Delivered'},'PATCH');tell('Delivery updated')
    })}>{r.status==='Allocated'?'Pick up':'Mark delivered'}</button>}</td></>}
   </tr>)}</tbody></table></div>}</section>
 }
 return <><header><div className="wrap flex items-center justify-between flex-wrap gap-3 py-4">
 <div className="flex items-center gap-3 text-xl font-bold"><Snowflake className="logo"/>Blanket Run</div>
 <nav className="flex justify-between max-sm:w-full">{sections.map((s,i)=>{const Icon=icons[i];return <button key={s} className={page===i?'active':''} disabled={busy} onClick={()=>{go(i);tell('');select('')}}><Icon size={17}/>{s}</button>})}</nav>
 </div></header>
 <main className="wrap py-8 grid gap-6">
 <div className="flex justify-between items-center"><div><small className="tracking-widest font-bold">WINTER RELIEF &nbsp; / &nbsp; COORDINATION</small>
 <h1 className="text-3xl font-bold mt-2">{page===1?'Donations & inventory':sections[page]}</h1></div>
 <button aria-label="Refresh" className="link" disabled={busy} onClick={()=>run()}><RefreshCw size={18} className={busy?'animate-spin':''}/>{busy?'Loading…':'Refresh'}</button></div>
 {(error||msg)&&<div role="status" className={error?'text-red-800':'text-teal-800'}>{msg} {error}</div>}
 {data&&<>{page===0?<><div className="grid grid-cols-2 lg:grid-cols-4 gap-4">{keys.map((k,i)=>{const Icon=metrics[i];return <article className="panel p-5" key={k}><Icon className="tile"/><div className="text-3xl font-bold my-2">{data.stock[k].toLocaleString()}</div>{i===0?'Total donated':k[0].toUpperCase()+k.slice(1)}</article>})}</div>
 <aside className="flex flex-wrap gap-4 items-center justify-between"><div><strong className="text-xl">{data.outstanding} {data.outstanding===1?'shelter needs':'shelters need'} blankets</strong><p>Review outstanding requests and plan your next run.</p></div><button className="primary" onClick={()=>go(2)}>View shelters <ArrowRight size={17}/></button></aside>
 {table(3)}{table(1)}</>:<>
 <section className="panel"><h2>{['','Record donation','Register shelter','Allocate blankets'][page]}<small>{page!==2&&data.stock.available+' blankets available'} {chosen&&' · '+chosen.remaining+' needed'}</small></h2>
 <form key={page} onInput={e=>delete e.currentTarget.dataset.id} onSubmit={submit}><fieldset disabled={busy} className="grid sm:grid-cols-2 lg:flex gap-4 items-end px-6 pb-6">
 {page===3&&<label>Shelter<select required name="shelter" value={site} onChange={e=>select(e.target.value)}><option value="">Choose shelter</option>{data.shelters.map(s=><option key={s.id} value={s.id} disabled={!s.remaining}>{s.name} · {s.location} ({s.remaining})</option>)}</select></label>}
 <label>{['','Collection centre','Shelter name','Volunteer name'][page]}<input required pattern=".*\S.*" maxLength={90} name="name"/></label>
 {page===2&&<label>Location<input required maxLength={90} name="location"/></label>}
 <label>{page===2?'Blankets required':'Quantity'}<input required type="number" name="quantity" min="1" max={page===3?Math.min(data.stock.available,chosen?.remaining??0):1000000}/></label>
 <button disabled={page===3&&!data.stock.available} className="primary">{['','Record donation','Add shelter','Create delivery'][page]}</button>
 </fieldset></form></section>{table(page)}</>}</>}
 </main></>
}
createRoot(document.getElementById('root')!).render(<App/>)

