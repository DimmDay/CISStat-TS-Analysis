import React from "react";
import "@testing-library/jest-dom";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { PreprocessingSmoothingOverview } from "./PreprocessingSmoothingOverview";

const diagnostics={normalized_roughness:0.4,difference_std_ratio:0.2,lag1_autocorrelation:0.7,high_frequency_power_share:0.1,standard_deviation:2};
const profile={column:'value',applicable:true,reason:null,n_observations:3,missing_count:0,order_source:'time_column',order_column:'date',frequency:'D',regular:true,selected_method:'sma',selected_parameters:{window:3},needs_smoothing:true,diagnostics_before:diagnostics,diagnostics_after:diagnostics,candidates:[],points:[{x:'2024-01-01',original:1,smoothed:1,residual:0}],residual_acf:[{lag:0,value:1}],spectrum:[{frequency:0.1,before:2,after:1}],warnings:[],recommendation:'Проверить эффект',methodology_note:'Контрольный профиль'};
const identity={result_ref:'vr-shown',context_id:'ctx-shown',data_revision:7,digest:null};

test('all smoothing tabs submit their own selection and remain exportable after queued without SVG',async()=>{
  const requests:any[]=[];
  global.fetch=jest.fn(async(input,init?:RequestInit)=>{
    if(String(input).endsWith('/visuals')){requests.push(JSON.parse(String(init?.body)));return {ok:true,status:202,json:async()=>({job:{job_id:'job-'+requests.length}})};}
    return {ok:true,status:200,json:async()=>({run_id:'RUN-SHOWN',context_id:'ctx-newer'})};
  }) as jest.Mock;
  render(React.createElement(PreprocessingSmoothingOverview,{profile,loading:false,error:null,noDataset:false,sourceIdentity:identity} as any));
  for(const [label,tab] of [['Ряд','series'],['Остаток / ACF','residual'],['Методы','methods'],['Спектр','spectrum'],['Диагностика','diagnostics']]){
    fireEvent.click(screen.getByRole('tab',{name:label}));
    const buttons=screen.getAllByRole('button',{name:/Скачать PNG/});expect(buttons).toHaveLength(1);
    expect(buttons[0]).toBeEnabled();fireEvent.click(buttons[0]);
    await waitFor(()=>expect(requests.at(-1)?.selection).toEqual({preprocessing_tab:tab}));
    expect(requests.at(-1)).toMatchObject({result_ref:'vr-shown',expected_context_id:'ctx-shown',expected_data_revision:7});
    expect(requests.at(-1).screen_svg).toBeUndefined();
  }
  expect(requests).toHaveLength(5);
});

test('a preprocessing view without its displayed response identity gives a precise disabled reason',()=>{
  render(React.createElement(PreprocessingSmoothingOverview,{profile,loading:false,error:null,noDataset:false} as any));
  expect(screen.getByRole('button',{name:/Скачать PNG/})).toBeDisabled();
  expect(screen.getByText(/дождитесь.*представлен/i)).toBeInTheDocument();
});

import {PreprocessingMissingOverview} from './PreprocessingMissingOverview';
const missingProfile={rule_source:'system',mode:'auto',status:'warning',status_reason:null,total_rows:3,total_columns:2,total_missing:1,missing_rate_pct:16.7,rows_with_missing:1,rows_with_missing_pct:33.3,empty_rows:0,columns:[{column:'value',dtype:'float64',semantic:'numeric',total_count:3,missing_count:1,non_missing_count:2,missing_pct:33.3,recommended_strategy:'median_mode',missing_examples:[1]}],row_histogram:[]};
function responseWithIdentity(body:any,ref:string){return {ok:true,status:200,headers:{get:(key:string)=>({'X-Visual-Result-Ref':ref,'X-Visual-Context-Id':'ctx-shown','X-Visual-Data-Revision':'7'} as any)[key]??null},json:async()=>body};}
test('raw tabs use their own response and ignore a late response from an unmounted tab',async()=>{
  let matrixResolve!:(value:any)=>void;const requests:any[]=[];
  global.fetch=jest.fn(async(input,init?:RequestInit)=>{
    const url=String(input);
    if(url.includes('missing-profile'))return responseWithIdentity(missingProfile,'vr-table');
    if(url.includes('missing-matrix'))return await new Promise(resolve=>{matrixResolve=resolve;});
    if(url.includes('missing-correlation'))return responseWithIdentity({columns:['A','B'],matrix:[[1,.2],[.2,1]]},'vr-correlation');
    if(url.endsWith('/visuals')){requests.push(JSON.parse(String(init?.body)));return {ok:true,status:202,json:async()=>({job:{job_id:'queued'}})};}
    return {ok:true,status:200,json:async()=>({run_id:'RUN-SHOWN'})};
  }) as jest.Mock;
  render(<PreprocessingMissingOverview/>);
  await screen.findByRole('tab',{name:'Матрица'});
  fireEvent.click(screen.getByRole('tab',{name:'Матрица'}));
  expect(screen.getAllByRole('button',{name:/Скачать PNG/})).toHaveLength(1);
  expect(screen.getByRole('button',{name:/Скачать PNG/})).toBeDisabled();
  fireEvent.click(screen.getByRole('tab',{name:'Корреляция'}));
  await waitFor(()=>expect(screen.getByRole('button',{name:/Скачать PNG/})).toBeEnabled());
  matrixResolve(responseWithIdentity({columns:['value'],bins:[{bin_index:0,row_start:0,row_end:2,row_count:3,missing_share:{value:.3}}],rows_per_bin:3,total_rows:3},'vr-late-matrix'));
  fireEvent.click(screen.getByRole('button',{name:/Скачать PNG/}));
  await waitFor(()=>expect(requests).toHaveLength(1));
  expect(requests[0]).toMatchObject({view_id:'preprocessing.missing.correlation',result_ref:'vr-correlation',selection:{preprocessing_tab:'correlation'}});
});

import {PreprocessingDecompositionOverview} from './PreprocessingDecompositionOverview';
import {invalidateChartDetailCache} from '../hooks/useChartDetailData';
test('expanded data and its export identity switch together; collapse restores compact identity',async()=>{
  invalidateChartDetailCache();
  const compact={column:'value',date_column:'date',applicable:true,reason:null,method:'STL',robust:true,frequency:'MS',period:12,n_points:2,sampled:false,original_count:2,trend_strength:.9,seasonal_strength:.7,residual_mean:0,residual_std:1,ljung_box_lag:1,ljung_box_pvalue:.4,jarque_bera_pvalue:.2,points:[{x:'2024-01-01',observed:2,trend:1,seasonal:1,resid:0}],seasonal_pattern:[],residual_acf:[],warnings:[],recommendation:'Готово',methodology_note:'STL'};
  const requests:any[]=[];
  global.fetch=jest.fn(async(input,init?:RequestInit)=>{
    const url=String(input);
    if(url.includes('decomposition-profile'))return responseWithIdentity({profile:{...compact,points:[{...compact.points[0],observed:42}]}},'vr-expanded');
    if(url.endsWith('/visuals')){requests.push(JSON.parse(String(init?.body)));return {ok:true,status:202,json:async()=>({job:{job_id:'queued'}})};}
    return {ok:true,status:200,json:async()=>({run_id:'RUN-SHOWN'})};
  }) as jest.Mock;
  render(React.createElement(PreprocessingDecompositionOverview,{profile:compact,sourceIdentity:identity,loading:false,error:null,noDataset:false} as any));
  fireEvent.click(screen.getByRole('button',{name:'Развернуть график до размера окна Обзора'}));
  await waitFor(()=>expect(global.fetch).toHaveBeenCalledWith(expect.stringContaining('detail_level=expanded'),expect.anything()));
  await waitFor(()=>expect(screen.getByRole('button',{name:/Скачать PNG/})).toBeEnabled());
  // Wait for the expanded response to be committed before clicking.
  await waitFor(()=>expect((global.fetch as jest.Mock).mock.results[0].type).toBe('return'));
  fireEvent.click(screen.getByRole('button',{name:/Скачать PNG/}));
  await waitFor(()=>expect(requests).toHaveLength(1));
  expect(requests[0].result_ref).toBe('vr-expanded');
  fireEvent.click(screen.getByRole('button',{name:'Свернуть график'}));
  await waitFor(()=>expect(screen.getByRole('button',{name:/Скачать PNG/})).toBeEnabled());
  fireEvent.click(screen.getByRole('button',{name:/Скачать PNG/}));
  await waitFor(()=>expect(requests).toHaveLength(2));
  expect(requests[1].result_ref).toBe('vr-shown');
});
