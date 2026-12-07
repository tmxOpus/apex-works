"""Checks the shipped JavaScript in JavaScriptCore with DOM/WebGL test doubles.
Not a substitute for GPU rendering or real-device browser testing.
macOS runner; Python 3 standard library only.
"""
import ctypes, json, pathlib, re
root=pathlib.Path(__file__).parent
js=re.search(r'<script>([\s\S]*?)</script>',(root/'index.html').read_text()).group(1)
mock=r'''
var storage={},timers=[];
var fakeGL={VERTEX_SHADER:1,FRAGMENT_SHADER:2,COMPILE_STATUS:3,LINK_STATUS:4,DEPTH_TEST:5,CULL_FACE:6,ARRAY_BUFFER:7,STATIC_DRAW:8,FLOAT:9,TRIANGLES:10,COLOR_BUFFER_BIT:16,DEPTH_BUFFER_BIT:32,
createShader:()=>({}),shaderSource:()=>{},compileShader:()=>{},getShaderParameter:()=>true,createProgram:()=>({}),attachShader:()=>{},linkProgram:()=>{},getProgramParameter:()=>true,useProgram:()=>{},getAttribLocation:()=>0,getUniformLocation:()=>0,enable:()=>{},disable:()=>{},createBuffer:()=>({}),bindBuffer:()=>{},bufferData:(t,a)=>{if(!a.every(Number.isFinite))throw Error('Non-finite mesh');},deleteBuffer:()=>{},enableVertexAttribArray:()=>{},vertexAttribPointer:()=>{},uniformMatrix4fv:(l,t,a)=>{if(!a.every(Number.isFinite))throw Error('Non-finite matrix');},drawArrays:()=>{},viewport:()=>{},clearColor:()=>{},clear:()=>{}};
var elements={};function element(k){return elements[k]||(elements[k]={textContent:'',innerHTML:'',style:{},value:'',classList:{toggle:()=>{}},addEventListener:()=>{},setPointerCapture:()=>{},clientWidth:550,clientHeight:346,getContext:()=>fakeGL});}
var document={querySelector:element,querySelectorAll:()=>[],addEventListener:()=>{},hidden:false};
var localStorage={getItem:k=>storage[k]||null,setItem:(k,v)=>storage[k]=v};var window={devicePixelRatio:1};var navigator={};var location={protocol:'file:'};
function requestAnimationFrame(){}function setTimeout(f){timers.push(f);return timers.length;}function clearTimeout(){}
'''
tests=r'''
var passed=[];function check(v,s){if(!v)throw Error(s);passed.push(s);}function reset(){state=fresh();race=null;result=null;view='base';}
check(PARTS.reduce((n,s)=>n+s.items.length,0)===18,'18 selectable parts');
for(let v of ['base','garage','team','season','archive']){setView(v);paint();}check(true,'All five scenes produce finite mesh and camera data');
reset();let cash0=state.cash;handle('upgradeBase');check(state.base===2&&state.cash===cash0-35000,'Base purchase spends once and raises level');
reset();selectedSlot=1;handle('part:1');check(state.parts[1]===1&&state.cash===66000,'Engine purchase installs and spends');let cash1=state.cash;handle('part:0');handle('part:1');check(state.cash===cash1,'Owned part can be reinstalled for free');check(stats()[0]===65&&stats()[3]===55,'Parts affect the intended stats');
reset();state.cash=0;selectedSlot=1;handle('part:1');check(state.cash===0&&state.parts[1]===0,'Insufficient funds cannot buy a part');
reset();startRace();tick(1);check(race.time===1&&race.cars[0].d>0,'Race advances without driving input');handle('pause');tick(1);check(race.time===1,'Paused race does not advance');handle('pause');
race.cars[0].tyres=20;race.cars[0].health=40;race.repair=true;race.nextTyre='soft';race.cars[0].request=true;let ticks=0;while(race.cars[0].pit===0&&ticks++<1500)tick(.05);check(race.cars[0].pit>0&&race.cars[0].pits===1,'Requested pit occurs at a start-line crossing');while(race.cars[0].pit>0)tick(.05);check(race.cars[0].tyres===100&&race.cars[0].health===100&&race.cars[0].compound==='soft','Pit replaces tyres and repairs vehicle');
handle('skip');check(race.done&&state.stage===1&&state.archive.length===1,'Skipping reaches a valid result');let paid=state.cash,points=state.points[0];finishRace();handle('skip');check(state.cash===paid&&state.points[0]===points&&state.stage===1,'Finished race cannot award prize money twice');
reset();for(let i=0;i<6;i++){startRace();handle('skip');race=null;}check(state.stage===6&&state.archive.length===6,'Full six-round championship completes');check(state.points.reduce((a,b)=>a+b,0)===6*POINTS.reduce((a,b)=>a+b,0),'Championship points are conserved');let careerCash=state.cash;handle('newSeason');check(state.stage===0&&state.season===2&&state.cash===careerCash&&state.points.every(x=>x===0),'New season preserves career and resets standings');
state.points=[10,10,0,0,0,0];state.places=fresh().places;state.places[1][0]=1;check(seasonRank(1)===1&&seasonRank(0)===2,'Season tie is resolved by wins');state.places[0][0]=1;check(seasonRank(0)===1&&seasonRank(1)===1,'Identical season records share a rank');
function run(granularity){reset();Math.random=()=>.5;startRace();race.cars[0].pace=2;while(!race.done)tick(granularity);return result.order.map(c=>c.d);}
let a=run(.05),b=run(.05);check(a.every((v,i)=>Math.abs(v-b[i])<1e-10),'Fixed simulation step is repeatable with fixed random seed');
reset();state.stage=3;state.tyre='hard';startRace();tick(10);let dryDistance=race.cars[0].d;reset();state.stage=3;state.tyre='wet';startRace();tick(10);check(race.cars[0].d>dryDistance,'Rain tyres have an advantage on the wet round');
reset();startRace();race.cars[0].pace=2;race.autoPit=true;while(race.time<225)tick(.05);check(race.cars[0].pits>=1,'Automatic pit rescues worn attacking tyres');
reset();state.name='<script>not html</script>';render();check(elements['#panel'].innerHTML.includes('&lt;script&gt;'),'Company name is HTML-escaped');save();check(JSON.parse(storage['apex-works-v1']).name===state.name,'Career is written to persistent storage');
reset();startRace();handle('camera');paint();handle('camera');paint();handle('skip');paint();check(true,'Race cameras and result scene produce finite render data');
JSON.stringify({passed:passed.length,checks:passed});
'''
lib=ctypes.CDLL('/System/Library/Frameworks/JavaScriptCore.framework/JavaScriptCore')
P=ctypes.c_void_p
for n,ret,args in [('JSGlobalContextCreate',P,[P]),('JSStringCreateWithUTF8CString',P,[ctypes.c_char_p]),('JSEvaluateScript',P,[P,P,P,P,ctypes.c_int,ctypes.POINTER(P)]),('JSValueToStringCopy',P,[P,P,ctypes.POINTER(P)]),('JSStringGetMaximumUTF8CStringSize',ctypes.c_size_t,[P]),('JSStringGetUTF8CString',ctypes.c_size_t,[P,ctypes.c_char_p,ctypes.c_size_t])]:
 f=getattr(lib,n);f.restype=ret;f.argtypes=args
ctx=lib.JSGlobalContextCreate(None);ex=P();src=lib.JSStringCreateWithUTF8CString((mock+'\n'+js+'\n'+tests).encode());res=lib.JSEvaluateScript(ctx,src,None,None,1,ctypes.byref(ex));target=ex.value or res
st=lib.JSValueToStringCopy(ctx,target,None);size=lib.JSStringGetMaximumUTF8CStringSize(st);buf=ctypes.create_string_buffer(size);lib.JSStringGetUTF8CString(st,buf,size);out=buf.value.decode();print(out)
if ex.value:raise SystemExit(1)
(root/'test_results.json').write_text(json.dumps(json.loads(out),ensure_ascii=False,indent=2))
