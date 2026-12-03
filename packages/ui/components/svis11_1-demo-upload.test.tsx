import React from 'react';
import {render,screen,fireEvent,waitFor} from '@testing-library/react';
import '@testing-library/jest-dom';
import {TsAnalysisUpload} from './TsAnalysisUpload';
import {AppShellProvider} from '../context/AppShellContext';
import {DEMO_DATASETS} from '../lib/demoDatasets';

jest.mock('sonner',()=>({toast:{success:jest.fn(),error:jest.fn(),warning:jest.fn()}}));

test('real demo card sends catalog identity and actual generated CSV through multipart upload',async()=>{
 const forms:FormData[]=[];
 const original=global.fetch;
 global.fetch=jest.fn(async(input,init?:RequestInit)=>{
  const url=String(input);
  if(url.endsWith('/upload')&&init?.method==='POST'){
   forms.push(init.body as FormData);
   // Stop after transport inspection. Scientific rendering is tested separately
   // through the real API/native source chain, without mocking its chart.
   return {ok:false,status:422,headers:new Headers(),json:async()=>({detail:'test transport captured'})} as Response;
  }
  const body=url.includes('/session/current')?{has_active_dataset:false,dataset:null,stages:{}}:
   url.includes('/target-column')?{has_dataset:false,target_column:null,available_columns:[]}:
   url.includes('/trace')?{run_id:null,nodes:[]}:{};
  return {ok:true,status:200,headers:new Headers(),json:async()=>body} as Response;
 }) as typeof fetch;
 try{
  render(<AppShellProvider><TsAnalysisUpload/></AppShellProvider>);
  fireEvent.click(await screen.findByTestId('demo-dataset-forecast_monitor_n150'));
  await waitFor(()=>expect(forms).toHaveLength(1));
  expect(forms[0].get('demo_id')).toBe('forecast_monitor_n150');
  expect(forms[0].get('demo_version')).toBe('1');
  const file=forms[0].get('file') as File;
  expect(file.name).toBe('forecast_monitor_synthetic_n150.csv');
  const csv=await new Promise<string>((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result));reader.onerror=reject;reader.readAsText(file);});
  expect(csv).toBe(DEMO_DATASETS[0].generateCsv());
 }finally{global.fetch=original;}
});
