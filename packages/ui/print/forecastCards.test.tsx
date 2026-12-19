import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {PrintCardsSection} from './printSections';

test('forecast sensitivity cards wrap full parameters inside the print width and paginate atomically',()=>{
 const label='#1: '+JSON.stringify({scenario:'Длинный_параметр'.repeat(40)});
 const spec={section_id:'main',renderer_kind:'html_cards' as const,title:null,axes:[],legend_ordering:[],table_headings:null,heatmap_scale:null,units:[]};
 const doc=new DOMParser().parseFromString(renderToStaticMarkup(<PrintCardsSection spec={spec} cards={[{label,value:'0'},{label:'Missing',value:'—'}]}/>),'text/html');
 const cards=doc.querySelectorAll<HTMLElement>('[data-print-keep="true"]');
 expect(cards).toHaveLength(2);
 expect(cards[0].textContent).toBe(label+'0');
 expect(cards[0].style.maxWidth).toBe('100%');
 expect(cards[0].style.minWidth).toBe('0');
 expect(cards[0].style.overflowWrap).toBe('anywhere');
 expect(cards[0].style.boxSizing).toBe('border-box');
 expect(cards[1].textContent).toBe('Missing—');
});
