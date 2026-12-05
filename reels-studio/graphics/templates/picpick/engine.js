/* PicPick short: each narrated beat gets its own purpose-built graphic scene. */
(function(){'use strict';
 const D=window.DATA,stage=document.getElementById('stage');
 const el=(tag,cls,parent,text)=>{let n=document.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=text;if(parent)parent.appendChild(n);return n;};
 const clamp=x=>Math.max(0,Math.min(1,x));const ease=x=>{x=clamp(x);return 1-Math.pow(1-x,3);};
 function head(root,k,title){el('div','pp-kicker',root,k);let h=el('div','pp-title',root);String(title||'').split('|').forEach((x,i)=>el('span',i?'accent':'',h,x));}
 function windowUI(parent,name){let w=el('div','pp-window',parent),top=el('div','pp-chrome',w);['red','yellow','green'].forEach(x=>el('i','pp-dot '+x,top));el('b','',top,name);return el('div','pp-view',w);}
 function webRows(parent,n){for(let i=0;i<n;i++){let row=el('div','pp-web-row',parent);el('div','pp-web-photo',row);let copy=el('div','pp-web-copy',row);for(let j=0;j<3;j++)el('i','',copy);}}
 function build(s){let p=s.payload||{},r={root:el('div','scene pp-scene',stage),parts:[],type:s.archetype};r.root.style.display='none';if(s.archetype==='endcard'){el('div','house-endcard-host',r.root);return r;}let root=r.root;
  if(s.archetype==='picpick_hook'){
   head(root,'THE OLD WORKFLOW','SCREENSHOT.|SWITCH APP.|DRAW ARROWS.');
   let lane=el('div','pp-hop-lane',root);['SCREENSHOT','IMAGE EDITOR','EXPLAIN'].forEach((x,i)=>{let card=el('div','pp-hop-card hop-'+i,lane);let pane=windowUI(card,x);webRows(pane,1);el('div','pp-hop-task',card,['CAPTURE','ANNOTATE','SEND'][i]);});r.cards=[...lane.children];r.parts=r.cards;el('div','pp-hop-arrows',root,'↗     ↗');
  }else if(s.archetype==='picpick_flow'){
   head(root,'SCROLL / CAPTURE / ANNOTATE','ONE PAGE.|ONE CAPTURE.');
   let browser=el('div','pp-browser',root);let view=windowUI(browser,'BROWSER · LONG PAGE');let page=el('div','pp-tall-page',view);webRows(page,6);
   r.page=page;r.crop=el('div','pp-snap-frame',browser);r.arrow=el('div','pp-mark-arrow',browser,'↙');
   let tag=el('div','pp-snap-tag',root,'CAPTURE FRAME LOCKED');r.parts=[browser,r.crop,r.arrow,tag];
  }else if(s.archetype==='picpick_capture'){
   head(root,'SCREEN RECORDING','SHOW THE PROCESS.|RECORD IT.');
   let desk=el('div','pp-record-desk',root),preview=el('div','pp-record-preview',desk);let v=windowUI(preview,'SCREEN PREVIEW');webRows(v,2);r.recordPage=v;
   let panel=el('div','pp-recorder',desk);el('div','pp-rec-title',panel,'SCREEN RECORDER');let rec=el('div','pp-rec-status',panel);el('i','pp-rec-dot',rec);el('b','',rec,'RECORDING');el('div','pp-rec-meta',panel,'MIC  ON     SYSTEM AUDIO  ON');let wave=el('div','pp-wave',panel);for(let i=0;i<38;i++)el('i','',wave);
   r.preview=preview;r.recorder=panel;r.wave=wave;r.parts=[preview,panel];
  }else if(s.archetype==='picpick_tools'){
   head(root,'PIXEL DETAIL / MEASUREMENTS','PICK A COLOR.|MEASURE THE GAP.');
   let canvas=el('div','pp-detail-canvas',root),image=el('div','pp-detail-art',canvas);el('div','pp-art-sky',image);el('div','pp-art-block',image);el('div','pp-art-lines',image);
   let cross=el('div','pp-sample-cross',canvas),swatch=el('div','pp-color-chip',root);el('b','',swatch,'#6C4CF1');let ruler=el('div','pp-measure-ruler',canvas);for(let i=0;i<25;i++)el('i','',ruler);let ends=el('div','pp-ruler-endpoints',canvas),measureDot=el('div','pp-ruler-cursor',canvas);r.parts=[canvas,swatch,ruler];r.cross=cross;r.swatch=swatch;r.ruler=ruler;r.ends=ends;r.measureDot=measureDot;
  }else if(s.archetype==='picpick_result'){
   head(root,'FINISHED SCREEN EXPLANATION','CAPTURED.|MARKED.|READY.');
   let result=el('div','pp-final-canvas',root),v=windowUI(result,'FINAL EDIT · READY TO SHARE');let canvas=el('div','pp-final-image',v);webRows(canvas,3);let box=el('div','pp-final-callout',canvas,'KEY DETAIL');let arrow=el('div','pp-final-arrow',canvas,'↖');r.parts=[result];r.finalBox=box;r.finalArrow=arrow;
  }return r;
 }
 D.scenes.forEach(s=>s._pp=build(s));
 window.setTime=function(t){let s=D.scenes.find(x=>t>=x.t0&&t<x.t1)||D.scenes[D.scenes.length-1],r=s._pp,local=Math.max(0,t-s.t0),dur=Math.max(.1,s.t1-s.t0);D.scenes.forEach(x=>x._pp.root.style.display=x===s?'block':'none');if(s.archetype==='endcard'){r.root.style.display='none';return;}
  const reveal=(e,at=.12,span=.44,dy=22)=>{let k=ease((local-at)/span);e.style.opacity=String(k);e.style.transform='translateY('+((1-k)*dy)+'px)';};
  if(r.parts)r.parts.forEach((e,i)=>reveal(e,.08+i*.28,.42,18));
  if(r.cards)r.cards.forEach((e,i)=>{let k=ease((local+(s.archetype==='picpick_hook'?.4:0)-.15-i*.36)/.48);e.style.opacity=String(k);e.style.transform='translateY('+((1-k)*45)+'px) rotate('+((1-k)*(i-1)*3)+'deg)';if(s.archetype==='picpick_hook')e.classList.toggle('active',i===Math.min(2,Math.floor((local+.1)/.82)));});
  if(r.page){let scroll=Math.min(245,Math.max(0,(local-.12)*28));r.page.style.transform='translateY('+(-scroll)+'px)';}if(r.recordPage){let scroll=Math.min(165,Math.max(0,local*38));r.recordPage.style.transform='translateY('+(-scroll)+'px)';}
  if(r.crop){let k=ease((local-.7)/.55);r.crop.style.opacity=String(k);r.crop.style.transform='scale('+(1.18-.18*k)+')';}
  if(r.arrow){let k=ease((local-1.18)/.56);r.arrow.style.opacity=String(k);r.arrow.style.transform='translate('+((1-k)*34)+'px,'+((1-k)*-24)+'px) rotate('+(18*(1-k))+'deg)';}
  if(r.wave){let k=ease((local-.8)/.45);r.wave.style.opacity=String(k);Array.from(r.wave.children).forEach((b,i)=>{b.style.height=(8+42*(.22+.78*Math.abs(Math.sin(local*6+i*.71))))+'px';});}
  if(r.cross){let k=ease((local-.35)/1.65);r.cross.style.left=(130+180*k)+'px';r.cross.style.top=(165+38*Math.sin(k*Math.PI))+'px';r.cross.style.opacity='1';let q=ease((local-2.05)/.48);r.swatch.style.opacity=String(q);r.swatch.style.transform='translateX('+(30*(1-q))+'px)';let m=ease((local-2.65)/Math.max(.7,dur*.38));r.ruler.style.transform='scaleX('+m+')';r.ruler.style.opacity=String(m);r.ends.style.opacity=String(m);let sweep=ease((local-3.0)/Math.max(.7,dur*.34));r.measureDot.style.opacity=String(sweep);r.measureDot.style.left=(95+600*sweep)+'px';}
  if(r.finalBox){let k=ease((local-.45)/.5);r.finalBox.style.opacity=String(k);r.finalBox.style.transform='scale('+(1.15-.15*k)+')';let q=ease((local-.95)/.5);r.finalArrow.style.opacity=String(q);r.finalArrow.style.transform='translate('+(30*(1-q))+'px,'+(20*(1-q))+'px) rotate('+(20*(1-q))+'deg)';}
 };
 window.ready=true;
})();
