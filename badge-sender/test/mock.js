window.B={mode:1,rx:[],bad:0,failAt:-1,free:5592,dropAt:-1,calls:0,noconn:false,ack:true};
(()=>{const ch=new EventTarget();let dev;const push=t=>{const b=new TextEncoder().encode(t),f=new Uint8Array(b.length+6);f[0]=0xa0;f[1]=13;f[4]=b.length;f.set(b,5);f[f.length-1]=-f.reduce((a,c)=>a+c,0)&255;
 for(const p of [f.slice(0,7),f.slice(7)]){ch.value=new DataView(p.buffer);ch.dispatchEvent(new Event("characteristicvaluechanged"))}};
ch.startNotifications=async()=>{setTimeout(()=>push(JSON.stringify({type:13,allspace:16384,freespace:B.free,devname:"",size:"368,368",time_mode:B.mode,brand:0})),30)};
const w={writeValueWithoutResponse:async f=>{B.calls++;if(B.calls===B.dropAt){dev.gatt.connected=false;dev.dispatchEvent(new Event("gattserverdisconnected"));throw new Error("gone")}
 f=new Uint8Array(f);if(B.calls===B.failAt){setTimeout(()=>push('{"msg":"GetPacketFail"}'),5);return}
 if(f.reduce((a,c)=>a+c,0)&255||f[0]!==0xf1||f[1]!==5||f.length!==f[6]*256+f[7]+9||f.length>509)B.bad++;
 const n=f[2]*256+f[3],i=n-1-(f[4]*256+f[5]);B.rx[i]=f.slice(8,-1);B.n=n;setTimeout(()=>push('{"msg":"GetPacketSuccess"}'),5)}};
dev=new EventTarget();dev.name="E-badge";dev.gatt={connected:false,connect:async()=>{if(B.noconn)throw new Error("x");dev.gatt.connected=true;return dev.gatt},disconnect(){dev.gatt.connected=false},getPrimaryService:async()=>({getCharacteristic:async u=>u===0x1f1?w:ch})};
Object.defineProperty(navigator,"bluetooth",{value:{requestDevice:async()=>{B.act=navigator.userActivation.isActive;return dev}}});})();
B.data=()=>{const t=B.rx.slice(0,B.n).reduce((a,p)=>a+p.length,0),o=new Uint8Array(t);let k=0;for(const p of B.rx.slice(0,B.n)){o.set(p,k);k+=p.length}let s="";for(const x of o)s+=String.fromCharCode(x);return btoa(s)};
