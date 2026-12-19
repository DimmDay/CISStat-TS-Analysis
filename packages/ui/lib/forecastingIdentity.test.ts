import {apiFetch} from './browserTransport';
import {compareForecasts, computeSensitivity, generateForecast,panelForecastCsv} from './forecasting';
jest.mock('./browserTransport',()=>({apiFetch:jest.fn()}));
const identity={result_ref:'selected-response',context_id:'context-1',data_revision:7,digest:null};
function response(body:unknown){
 const values:Record<string,string>={'X-Visual-Result-Ref':identity.result_ref,'X-Visual-Context-Id':identity.context_id,'X-Visual-Data-Revision':'7'};
 (apiFetch as jest.Mock).mockResolvedValue({ok:true,json:async()=>body,headers:{get:(key:string)=>values[key]??null}});
}
test('forecast retains identity from its own scientific response',async()=>{
 response({forecast_id:'selected'});
 expect((await generateForecast({model_card_id:'card'})).visualIdentity).toEqual(identity);
});
test('comparison identity belongs to the complete compared response',async()=>{
 response({forecasts:[{forecast_id:'one'},{forecast_id:'two'}]});
 const result=await compareForecasts(['one','two']);
 expect(result.visualIdentity).toEqual(identity);
 expect(result.forecasts).toHaveLength(2);
 expect(result.forecasts[0].visualIdentity).toBeUndefined();
});
test('sensitivity returns a distinct identity without inventing a chart identity',async()=>{
 response({forecast_id:'selected',sensitivity:{combos:[]}});
 const result=await computeSensitivity('selected');
 expect(result.sensitivityIdentity).toEqual(identity);
 expect(result.visualIdentity).toBeUndefined();
});

test('panel CSV quotes entity names and retains zeros and absent intervals',()=>{
 expect(panelForecastCsv([{entity:'A,"B"\nC',dates:['2026-01-01'],point:[0],lower:null,upper:[null]}])).toBe('entity,date,point,lower,upper\r\n"A,""B""\nC",2026-01-01,0,,\r\n');
});
