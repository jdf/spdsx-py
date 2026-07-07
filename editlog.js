// editlog.js — show every write EXCEPT the repetitive 0x16 status heartbeat,
// so a pad-link edit stands out. Spawn from launch:
//   frida -f "/Applications/SPD-SX PRO App.app/Contents/MacOS/SPD-SX PRO App" -l editlog.js
// Then: change ONE pad-link group. Report every block printed.

function res(s){ try { return Module.findGlobalExportByName(s); } catch(e){ return null; } }
const fds = new Set();
["open","open$NOCANCEL"].forEach(s=>{ const p=res(s); if(!p) return;
  Interceptor.attach(p,{ onEnter(a){ try{this.p=a[0].readUtf8String();}catch(e){this.p=null;} },
    onLeave(r){ const fd=r.toInt32(); if(this.p&&this.p.indexOf("usbmodem")!==-1&&fd>=0){ fds.add(fd);} } }); });

function h(a){ return Array.from(a,b=>b.toString(16).padStart(2,'0')).join(' '); }

["write","write$NOCANCEL"].forEach(sym=>{ const p=res(sym); if(!p) return;
  Interceptor.attach(p,{
    onEnter(a){ this.fd=a[0].toInt32(); this.buf=a[1]; this.n=a[2].toInt32(); },
    onLeave(){
      if(!fds.has(this.fd) || this.n<20 || this.n>2048) return;
      const raw=new Uint8Array(this.buf.readByteArray(this.n));
      // find payload start (after 16B hdr + 4B len)
      const ln = raw[16]|(raw[17]<<8)|(raw[18]<<16)|(raw[19]<<24);
      const pay = raw.slice(20,20+ln);
      // suppress the 0x16 status poll: payload f0 41 6a 03 16 ...
      if(pay.length>=5 && pay[0]==0xf0 && pay[1]==0x41 && pay[4]==0x16) return;
      console.log(`\nWRITE ${this.n}B  payload(${ln}): ${h(pay)}`);
    }
  });
});
console.log("editlog ready — change ONE pad-link group now");
