import React from 'react';
import '@testing-library/jest-dom';
import {render,screen,fireEvent,waitFor} from '@testing-library/react';
import {EdaDistributionOverview} from './EdaDistributionOverview';
const identity={result_ref:'vr-shown',context_id:'ctx-shown',data_revision:7,digest:null};
const profile={column:'value',applicable:true,reason:null,n_observations:100,missing_count:0,min_observations:20,alpha:.05,requested_bins:20,bins:20,is_discrete:false,unique_count:100,mean:1,median:1,std:1,q1:0,q3:2,iqr:2,mad:1,skewness:0,excess_kurtosis:0,shape_label:'Форма',normality_applicable:true,normality_status:'compatible',qq_r:.9,qq_slope:1,qq_intercept:0,tests:[],histogram:[{x0:0,x1:2,count:100,density:.5,normal_expected_count:98}],density:[{x:1,empirical:.5,normal:.4}],qq:[{theoretical:0,observed:1,reference:1}],cdf:[{x:1,empirical:.5,normal:.4}],recommendation:'Проверить',recommendations:[],warnings:[]};
test('all distribution tabs export their displayed response and reset queued on switch',async()=>{
 const requests:any[]=[];
 global.fetch=jest.fn(async(input,init?:RequestInit)=>String(input).endsWith('/visuals')?(requests.push(JSON.parse(String(init?.body))),{ok:true,status:202,json:async()=>({job:{job_id:'queued'}})}):{ok:true,status:200,json:async()=>({run_id:'RUN-SHOWN',context_id:'ctx-newer'})}) as jest.Mock;
 render(React.createElement(EdaDistributionOverview,{profile,loading:false,error:null,noDataset:false,parameters:{alpha:.05,bins:20},onParametersChange:()=>{},sourceIdentity:identity} as any));
 for(const [label,tab] of [['Гистограмма','histogram'],['Плотность','density'],['Q–Q','qq'],['F(x)','cdf'],['Тесты','tests']]){
  fireEvent.click(screen.getByRole('tab',{name:label}));
  const buttons=screen.getAllByRole('button',{name:/Скачать PNG/});expect(buttons).toHaveLength(1);expect(buttons[0]).toBeEnabled();fireEvent.click(buttons[0]);
  await waitFor(()=>expect(requests.at(-1)?.selection).toEqual({eda_tab:tab}));
  expect(requests.at(-1)).toMatchObject({result_ref:'vr-shown',expected_context_id:'ctx-shown',expected_data_revision:7});
  expect(requests.at(-1).screen_svg).toBeUndefined();
 }
 expect(requests).toHaveLength(5);
});
test('the export is disabled until the actual displayed response identity is available',()=>{
 render(React.createElement(EdaDistributionOverview,{profile,loading:false,error:null,noDataset:false,parameters:{alpha:.05,bins:20},onParametersChange:()=>{}} as any));
 expect(screen.getByRole('button',{name:/Скачать PNG/})).toBeDisabled();
 expect(screen.getByText(/дождитесь.*представлен/i)).toBeInTheDocument();
});

import catalog from '../../../config/eda_print_scenes.json';
import responses from '../../../tests/fixtures/eda_tabs/ui-responses.json';
import {EdaDescriptiveOverview} from './EdaDescriptiveOverview';
import {EdaCorrelationOverview} from './EdaCorrelationOverview';
import {EdaStationarityOverview} from './EdaStationarityOverview';
import {EdaSeasonalityOverview} from './EdaSeasonalityOverview';
import {EdaStructuralBreaksOverview} from './EdaStructuralBreaksOverview';
import {EdaIhOverview} from './EdaIhOverview';
import {EdaFeatureSelectionOverview} from './EdaFeatureSelectionOverview';
import {EdaValidationStrategyOverview} from './EdaValidationStrategyOverview';
import {EdaModelMatrixOverview} from './EdaModelMatrixOverview';
import {invalidateChartDetailCache} from '../hooks/useChartDetailData';
const components:any={descriptive:EdaDescriptiveOverview,distribution:EdaDistributionOverview,correlation:EdaCorrelationOverview,stationarity:EdaStationarityOverview,seasonality:EdaSeasonalityOverview,structural:EdaStructuralBreaksOverview,ih:EdaIhOverview,feature_select:EdaFeatureSelectionOverview,validation_strategy:EdaValidationStrategyOverview,model_matrix:EdaModelMatrixOverview};
const settings:any={distribution:{alpha:.05,bins:20},seasonality:{minCycles:3,maxCandidates:6},stationarity:{alpha:.05,rollingWindow:20},structural:{alpha:.05,minSegment:20,penaltyMultiplier:1},ih:{sharpness:.25,minSamples:20,topK:10,maxLag:3},feature_select:{alpha:.05,maxLag:3,correlationThreshold:.3,vifThreshold:5,differenceOrder:0},validation_strategy:{strategy:'expanding',horizon:12,nSplits:5,gap:0,trainWindow:60},model_matrix:{task:'forecast',horizon:12}};
function reply(body:any,ref:string){return {ok:true,status:200,headers:{get:(k:string)=>({'X-Visual-Result-Ref':ref,'X-Visual-Context-Id':'ctx-shown','X-Visual-Data-Revision':'7'} as any)[k]??null},json:async()=>body};}
for(const stop of Object.keys(components))test(`all ${stop} tab controls use exactly their catalog scene and response`,async()=>{
 const scenes=catalog.scenes.filter(s=>s.stop===stop),requests:any[]=[];
 global.fetch=jest.fn(async(input,init?:RequestInit)=>{
  const url=String(input);
  if(url.includes('/dataset/distribution?'))return reply(responses.distribution,'vr-distribution');
  if(url.endsWith('/visuals')){requests.push(JSON.parse(String(init?.body)));return {ok:true,status:202,json:async()=>({job:{job_id:'queued'}})};}
  return {ok:true,status:200,json:async()=>({run_id:'RUN-SHOWN',context_id:'ctx-newer'})};
 }) as jest.Mock;
 render(React.createElement(components[stop],{profile:(responses as any)[scenes[0].source],sourceIdentity:identity,activeFeature:'value',loading:false,error:null,noDataset:false,parameters:settings[stop],onParametersChange:()=>{},maxLags:40,onMaxLagsChange:()=>{}}));
 for(const scene of scenes){
  fireEvent.click(screen.getByRole('tab',{name:scene.label}));
  await waitFor(()=>expect(screen.getByRole('button',{name:/Скачать PNG/})).toBeEnabled());
  expect(screen.getAllByRole('button',{name:/Скачать PNG/})).toHaveLength(1);
  fireEvent.click(screen.getByRole('button',{name:/Скачать PNG/}));
  await waitFor(()=>expect(requests.at(-1)?.selection?.eda_tab).toBe(scene.tab));
  expect(requests.at(-1).view_id).toBe(scene.view_id);
  expect(requests.at(-1).result_ref).toBe(stop==='descriptive'&&scene.tab!=='table'?'vr-distribution':'vr-shown');
  expect(requests.at(-1).screen_svg).toBeUndefined();
 }
 expect(requests).toHaveLength(scenes.length);
});
test('changing matrix method resets the same-tab queued control and exports the new method',async()=>{
 const requests:any[]=[];global.fetch=jest.fn(async(input,init?:RequestInit)=>String(input).endsWith('/visuals')?(requests.push(JSON.parse(String(init?.body))),{ok:true,status:202,json:async()=>({job:{job_id:'queued'}})}):{ok:true,status:200,json:async()=>({run_id:'RUN-SHOWN'})}) as jest.Mock;
 render(React.createElement(EdaFeatureSelectionOverview,{profile:responses['eda-feature-selection'],sourceIdentity:identity,loading:false,error:null,noDataset:false,parameters:settings.feature_select,onParametersChange:()=>{}} as any));
 fireEvent.click(screen.getByRole('tab',{name:'Матрица'}));fireEvent.click(screen.getByRole('button',{name:/Скачать PNG/}));
 await waitFor(()=>expect(requests).toHaveLength(1));expect(requests[0].selection.method).toBe('pearson');
 fireEvent.click(screen.getByRole('button',{name:'Spearman'}));
 fireEvent.click(screen.getByRole('button',{name:/Скачать PNG/}));
 await waitFor(()=>expect(requests).toHaveLength(2));expect(requests[1].selection).toEqual({eda_tab:'matrix',method:'spearman'});
});
test('structural expanded response and compact response keep their own identity',async()=>{
 invalidateChartDetailCache();const requests:any[]=[];
 global.fetch=jest.fn(async(input,init?:RequestInit)=>{
  const url=String(input);
  if(url.includes('eda-structural-breaks'))return reply(responses['eda-structural-breaks'],'vr-expanded');
  if(url.endsWith('/visuals')){requests.push(JSON.parse(String(init?.body)));return {ok:true,status:202,json:async()=>({job:{job_id:'queued'}})};}
  return {ok:true,status:200,json:async()=>({run_id:'RUN-SHOWN'})};
 }) as jest.Mock;
 render(React.createElement(EdaStructuralBreaksOverview,{profile:responses['eda-structural-breaks'],sourceIdentity:identity,loading:false,error:null,noDataset:false,parameters:settings.structural,onParametersChange:()=>{}} as any));
 fireEvent.click(screen.getByRole('button',{name:'Развернуть график до размера окна Обзора'}));
 await waitFor(()=>expect(global.fetch).toHaveBeenCalledWith(expect.stringContaining('detail_level=expanded'),expect.anything()));
 await waitFor(()=>expect(screen.getByRole('button',{name:/Скачать PNG/})).toBeEnabled());
 fireEvent.click(screen.getByRole('button',{name:/Скачать PNG/}));await waitFor(()=>expect(requests).toHaveLength(1));expect(requests[0].result_ref).toBe('vr-expanded');
 fireEvent.click(screen.getByRole('button',{name:'Свернуть график'}));
 await waitFor(()=>expect(screen.getByRole('button',{name:/Скачать PNG/})).toBeEnabled());
 fireEvent.click(screen.getByRole('button',{name:/Скачать PNG/}));await waitFor(()=>expect(requests).toHaveLength(2));expect(requests[1].result_ref).toBe('vr-shown');
});
test('descriptive distribution ignores a late response of the previous feature',async()=>{
 let oldResolve!:(value:any)=>void;const requests:any[]=[];
 global.fetch=jest.fn(async(input,init?:RequestInit)=>{
  const url=String(input);
  if(url.includes('/dataset/distribution?')){
   if(url.includes('column=value'))return new Promise(resolve=>{oldResolve=resolve;});
   return reply({...responses.distribution,column:'aux'},'vr-aux');
  }
  if(url.endsWith('/visuals')){requests.push(JSON.parse(String(init?.body)));return {ok:true,status:202,json:async()=>({job:{job_id:'queued'}})};}
  return {ok:true,status:200,json:async()=>({run_id:'RUN-SHOWN'})};
 }) as jest.Mock;
 const props={profile:responses.stats,sourceIdentity:identity,activeFeature:'value',loading:false,error:null,noDataset:false};
 const view=render(React.createElement(EdaDescriptiveOverview,props as any));
 fireEvent.click(screen.getByRole('tab',{name:'Гистограмма'}));
 expect(screen.getByRole('button',{name:/Скачать PNG/})).toBeDisabled();
 view.rerender(React.createElement(EdaDescriptiveOverview,{...props,activeFeature:'aux'} as any));
 await waitFor(()=>expect(screen.getByRole('button',{name:/Скачать PNG/})).toBeEnabled());
 oldResolve(reply(responses.distribution,'vr-late-value'));
 fireEvent.click(screen.getByRole('button',{name:/Скачать PNG/}));
 await waitFor(()=>expect(requests).toHaveLength(1));expect(requests[0].result_ref).toBe('vr-aux');
});
