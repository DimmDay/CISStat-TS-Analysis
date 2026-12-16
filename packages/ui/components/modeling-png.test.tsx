import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {ModelingTraceabilityOverview} from './ModelingTraceabilityOverview';
import {BacktestOofChart} from './BacktestOofChart';
import {ModelingWorkflowOverview} from './ModelingWorkflowOverview';
import {apiFetch} from '../lib/browserTransport';
jest.mock('../lib/browserTransport',()=>({apiFetch:jest.fn()}));
jest.mock('./VisualExportButton',()=>({VisualExportButton:function Export(p:any){const [queued,setQueued]=require('react').useState(false);return <button data-testid="export" data-queued={String(queued)} onClick={()=>setQueued(true)} disabled={p.disabled} data-selection={JSON.stringify(p.selection)} data-ref={p.sourceIdentity?.result_ref}/>;},VisualExportChartScope:(p:any)=><div data-testid="scope" data-selection={JSON.stringify(p.selection)} data-ref={p.sourceIdentity?.result_ref}/> }));
const identity={result_ref:'shown',context_id:'context',data_revision:3,digest:null};
test('all trace groups carry their selected group and shown-response identity',()=>{
 const context:any={visualIdentity:identity,traceability:{nodes:[],summary:{total:0,done:0,warning:0,blocking:0}}};
 render(<ModelingTraceabilityOverview context={context}/>);
 for(const [label,group] of [['Валидация','validation'],['Предобработка','preprocessing'],['EDA','eda']]){
  fireEvent.click(screen.getByRole('button',{name:label}));
  expect(screen.getByTestId('export').getAttribute('data-selection')).toBe(JSON.stringify({node_filter:group}));
  expect(screen.getByTestId('export').getAttribute('data-ref')).toBe('shown');
 }
});
test('OOF selects the actual model and replaces the export when model changes',()=>{
 const body:any={model_id:'a',visualIdentity:identity,model_name:'A',oof_predictions:[{index:0,label:'2025-01-01',fold:1,horizon_step:1,actual:1,predicted:2}]};
 const {rerender}=render(<BacktestOofChart result={body}/>);
 expect(screen.getByTestId('scope').getAttribute('data-selection')).toBe('{"model":"a"}');
 rerender(<BacktestOofChart result={{...body,model_id:'b'}}/>);
 expect(screen.getByTestId('scope').getAttribute('data-selection')).toBe('{"model":"b"}');
});
test('diagnostics exports the received model response and stage change blocks stale export',async()=>{
 (apiFetch as jest.Mock).mockResolvedValue({ok:true,json:async()=>({model_id:'a',diagnostics:[]}),headers:{get:(k:string)=>({'X-Visual-Result-Ref':'shown','X-Visual-Context-Id':'context','X-Visual-Data-Revision':'3'} as any)[k]}});
 const {rerender}=render(<ModelingWorkflowOverview stageId="diagnostics" modelIds={['a']}/>);
 expect((screen.getByTestId('export') as HTMLButtonElement).disabled).toBe(true);
 fireEvent.click(screen.getByRole('button',{name:'Проверить остатки'}));
 await waitFor(()=>expect(screen.getByTestId('export').getAttribute('data-ref')).toBe('shown'));
 expect(screen.getByTestId('export').getAttribute('data-selection')).toBe('{"model":"a"}');
 rerender(<ModelingWorkflowOverview stageId="model_card" modelIds={['a']}/>);
 expect((screen.getByTestId('export') as HTMLButtonElement).disabled).toBe(true);
});

test('changing the shown comparison filter resets the queued PNG state',async()=>{
 const body={ranking:[],comparison_signature:'comparison',cohort_id:'cohort',error_correlation:{n_points:10,model_ids:[],values:[]},mase_context:{seasonal_period:12,horizon:1},warnings:[]};
 (apiFetch as jest.Mock).mockResolvedValue({ok:true,json:async()=>body,headers:{get:(k:string)=>({'X-Visual-Result-Ref':'shown','X-Visual-Context-Id':'context','X-Visual-Data-Revision':'3'} as any)[k]}});
 render(<ModelingWorkflowOverview stageId="comparison" modelIds={['a']}/>);
 fireEvent.click(screen.getByRole('button',{name:'Сравнить модели'}));
 await waitFor(()=>expect(screen.getByTestId('export').getAttribute('data-ref')).toBe('shown'));
 fireEvent.click(screen.getByTestId('export'));
 expect(screen.getByTestId('export').getAttribute('data-queued')).toBe('true');
 fireEvent.change(screen.getByLabelText('Фильтр baseline'),{target:{value:'eligible'}});
 expect(screen.getByTestId('export').getAttribute('data-queued')).toBe('false');
 expect(JSON.parse(screen.getByTestId('export').getAttribute('data-selection')!).baseline_filter).toBe('eligible');
});
