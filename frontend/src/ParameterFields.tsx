import {useEffect,useState} from "react";
type Field={path:(string|number)[];label:string;min?:number;max?:number;step?:number;type?:string};
export function ParameterFields({spec,onChange}:{spec:object;onChange:(path:(string|number)[],value:number|boolean)=>void}){
 const [fields,setFields]=useState<Field[]>([]),[error,setError]=useState("");
 useEffect(()=>{fetch("/api/production/parameters").then(r=>{if(!r.ok)throw new Error("Parameter definitions unavailable");return r.json();}).then(d=>setFields(d.fields)).catch(e=>setError(String(e)));},[]);
 function read(path:(string|number)[]):unknown{return path.reduce<unknown>((v,k)=>(v as Record<string|number,unknown>)?.[k],spec);}
 return <>{error&&<p role="alert">{error}</p>}{!fields.length&&!error&&<p role="status">Loading controls…</p>}{fields.map(f=><label key={f.label}>{f.label}{f.type==="boolean"?<input type="checkbox" checked={Boolean(read(f.path))} onChange={e=>onChange(f.path,e.target.checked)}/>:<input type="number" min={f.min} max={f.max} step={f.step} value={Number(read(f.path)??0)} onChange={e=>onChange(f.path,+e.target.value)}/>}</label>)}</>;
}
