import React from 'react';
import {createRoot} from 'react-dom/client';
import {FlaskConical} from 'lucide-react';
import {Overview} from './Overview';
import {api,type Mode,type Summary} from './api';
import './style.css';

function App(){
 const [items,setItems]=React.useState<Summary[]>([]),[mode,setMode]=React.useState<Mode>('real');
 const [error,setError]=React.useState('');
 React.useEffect(()=>{api<Summary[]>('experiments').then(setItems).catch(e=>setError(e.message))},[]);
 return <main><h1><FlaskConical/> TestLab AI</h1>{error&&<p role="alert">{error}</p>}<Overview items={items} mode={mode} setMode={setMode} go={()=>{location.href='/docs'}} select={id=>{location.href='/api/experiments/'+id}}/></main>;
}
createRoot(document.getElementById('root')!).render(<App/>);
