import {loadV4Policy} from './v4-policy.js?v=37';
import { chooseMove } from './ai.js?v=37';
import { loadModel } from './rl-model.js?v=37';
import { chooseLearnedMove } from './rl-search.js?v=37';
import { chooseFastMove, webSearchOptions } from './fast-search.js?v=37';
import { loadHL } from './hl12.js?v=37';
// A failed V31 download is not retried on every move; it is retried once when the AI is started
// again (the page marks the first request of each start as fresh).
let v31Failed=false,fullFailed=false;
self.onmessage = async ({ data }) => {
  // searchMs: time spent searching for this request (model loading excluded), shown under the AI button.
  let searchMs=0;const timed=f=>{const t0=performance.now();try{return f();}finally{searchMs+=performance.now()-t0;}};
  try {
    if(data.fresh)v31Failed=fullFailed=false;
    const options={remaining:data.remaining};
    if(data.policy==='rl-hl13'||data.policy==='rl-hl12'||data.policy==='rl-fast'||data.policy==='rl-full'||data.policy==='rl-v4') {
      let result,policy=data.policy,fallback;
      if(policy==='rl-hl12'||policy==='rl-hl13'){
        try {
          const choose=await loadHL(policy, ({loaded,total}) =>
            self.postMessage({id:data.id,analysis:data.analysis,type:'progress',loaded,total}));
          result=timed(()=>choose(data));
        } catch (error) {
          console.warn(policy+' unavailable', error);
          if (data.analysis) throw error;
          fallback=policy==='rl-hl13'?'hl13-load':'hl12-load'; policy='rl-fast';
        }
      }
      if(policy==='rl-full'){
        // Full precision: the same search on the float32 residuals (30.4 MB download). If it cannot
        // load, continue with the standard model below.
        try{if(fullFailed)throw new Error('full unavailable');
          const model=await loadModel('v31f',({loaded,total})=>self.postMessage({id:data.id,analysis:data.analysis,type:'progress',loaded,total}));
          const stats={};result=timed(()=>chooseFastMove(data.board,data.next,model,{...options,...webSearchOptions(data.board),clampLeaf:true,cycle:data.cycle,stats}));
          if(result.unsupported){policy='rl-v4';result=undefined;}else result.values=stats.values;
        }catch{fullFailed=true;policy='rl-fast';fallback='full-load';}
      }
      if(policy==='rl-fast'){
        // V31 release: five-move search, probability cutoff 0.01, clamped leaves,
        // 160 ms soft budget (since V43: six moves, cutoff 0.005, 400 ms on every move), on the V31 model: four-cell tables plus float16 five-cell residuals
        // for stages 1-3 (17.4 MB gzip download, 32 MB decoded, with progress reports). If it cannot load,
        // fall back to the V23 four-cell model, then to V4. Since V35 the search also uses the public
        // bonus-cycle state (data.cycle); the V4 and classic fallbacks keep the constant 1/21.
        let model;
        const progress=({loaded,total})=>self.postMessage({id:data.id,analysis:data.analysis,type:'progress',loaded,total});
        try{if(v31Failed)throw new Error('V31 unavailable');model=await loadModel('v31',progress);}
        catch{
          v31Failed=true;
          try{model=await loadModel('v23');fallback='v31-load';}catch{policy='rl-v4';fallback='fast-load';}
        }
        if(model){const stats={};result=timed(()=>chooseFastMove(data.board,data.next,model,{...options,...webSearchOptions(data.board),clampLeaf:true,cycle:data.cycle,stats}));if(result.unsupported){policy='rl-v4';result=undefined;}else result.values=stats.values;}
      }
      if(policy==='rl-v4'){
        let model;
        try{model=await loadV4Policy();}
        catch{self.postMessage({id:data.id,analysis:data.analysis,...timed(()=>chooseMove(data.board,data.next,options)),searchMs,policy:'classic',fallback:'load'});return;}
        result=timed(()=>chooseLearnedMove(data.board,data.next,model.score,options));
      }
      if(!result.unsupported){self.postMessage({id:data.id,analysis:data.analysis,...result,searchMs,policy,...(fallback?{fallback}:{})});return;}
      self.postMessage({id:data.id,analysis:data.analysis,...timed(()=>chooseMove(data.board,data.next,options)),searchMs,policy:'classic',fallback:'range'});
    } else self.postMessage({id:data.id,analysis:data.analysis,...timed(()=>chooseMove(data.board,data.next,options)),searchMs,policy:'classic'});
  } catch {
    self.postMessage({ id:data.id, analysis:data.analysis, error:true });
  }
};
